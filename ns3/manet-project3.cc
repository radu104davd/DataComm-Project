#include "ns3/aodv-module.h"
#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/dsdv-module.h"
#include "ns3/flow-monitor-module.h"
#include "ns3/internet-module.h"
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/olsr-module.h"
#include "ns3/wifi-module.h"

#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <string>
#include <vector>

using namespace ns3;
namespace fs = std::filesystem;

static double g_warmup = 20.0;
static uint64_t g_txPacketsAfterWarmup = 0;
static uint64_t g_rxPacketsAfterWarmup = 0;
static uint64_t g_ctrlPacketsAfterWarmup = 0;
static std::ofstream g_pktCsv;

struct FlowSender
{
    Ptr<Socket> socket;
    uint32_t flowId;
    uint32_t seq;
    uint32_t packetSize;
    double interval;
    double stopTime;
    bool bursty;
};

static void
SendCbrPacket(std::shared_ptr<FlowSender> sender)
{
    double now = Simulator::Now().GetSeconds();
    if (now >= sender->stopTime)
    {
        return;
    }

    SeqTsHeader seqTs;
    seqTs.SetSeq(sender->seq++);
    uint32_t payloadSize = (sender->packetSize > seqTs.GetSerializedSize())
                               ? (sender->packetSize - seqTs.GetSerializedSize())
                               : 0;
    Ptr<Packet> pkt = Create<Packet>(payloadSize);
    pkt->AddHeader(seqTs);

    sender->socket->Send(pkt);

    if (now >= g_warmup)
    {
        g_txPacketsAfterWarmup++;
    }

    double nextInterval = sender->interval;
    if (sender->bursty && std::fmod(now, 30.0) < 3.0)
    {
        nextInterval = 0.1; // Extensia C: 10 Hz timp de 3 s la fiecare 30 s
    }
    Simulator::Schedule(Seconds(nextInterval), &SendCbrPacket, sender);
}

static void
RecvCbrPacket(uint32_t flowId, Ptr<Socket> socket)
{
    Ptr<Packet> pkt;
    Address from;
    while ((pkt = socket->RecvFrom(from)))
    {
        SocketIpTtlTag ttlTag;
        uint32_t hops = 1;
        if (pkt->PeekPacketTag(ttlTag))
        {
            uint8_t ttl = ttlTag.GetTtl();
            hops = (ttl <= 64 && ttl > 0) ? (65 - ttl) : 1;
        }

        SeqTsHeader seqTs;
        pkt->RemoveHeader(seqTs);

        double txTime = seqTs.GetTs().GetSeconds();
        double rxTime = Simulator::Now().GetSeconds();

        if (txTime >= g_warmup)
        {
            g_rxPacketsAfterWarmup++;
            double delayMs = (rxTime - txTime) * 1000.0;
            g_pktCsv << flowId << "," << seqTs.GetSeq() << ","
                     << std::fixed << std::setprecision(6) << txTime << ","
                     << rxTime << "," << delayMs << "," << hops << "\n";
        }
    }
}

// Numara pachetele de control la nivel IPv4 L3 (fara header MAC/LLC) dupa warm-up
// Porturi standard ns-3: AODV = 654, OLSR = 698, DSDV = 269
static void
Ipv4TxTrace(Ptr<const Packet> packet, Ptr<Ipv4> ipv4, uint32_t interface)
{
    if (Simulator::Now().GetSeconds() < g_warmup)
    {
        return;
    }

    Ptr<Packet> copy = packet->Copy();
    Ipv4Header ipHdr;
    if (copy->GetSize() < ipHdr.GetSerializedSize())
    {
        return;
    }
    copy->RemoveHeader(ipHdr);

    if (ipHdr.GetProtocol() == 17) // UDP
    {
        UdpHeader udpHdr;
        if (copy->GetSize() >= udpHdr.GetSerializedSize())
        {
            copy->PeekHeader(udpHdr);
            uint16_t dport = udpHdr.GetDestinationPort();
            uint16_t sport = udpHdr.GetSourcePort();
            if (dport == 654 || sport == 654 ||
                dport == 698 || sport == 698 ||
                dport == 269 || sport == 269)
            {
                g_ctrlPacketsAfterWarmup++;
            }
        }
    }
}

int
main(int argc, char* argv[])
{
    auto wallStart = std::chrono::steady_clock::now();

    std::string protocol = "AODV";
    uint32_t nNodes = 50;
    double speed = 0.0;
    uint32_t seed = 1;
    double simTime = 200.0;
    double warmup = 20.0;
    bool bursty = false;
    std::string outDir = "results";

    CommandLine cmd(__FILE__);
    cmd.AddValue("protocol", "Routing protocol: AODV, OLSR, DSDV", protocol);
    cmd.AddValue("nNodes", "Number of MANET nodes (25, 50, 100)", nNodes);
    cmd.AddValue("speed", "Node speed in m/s (0, 1, 10)", speed);
    cmd.AddValue("seed", "Independent RNG seed (1..5)", seed);
    cmd.AddValue("simTime", "Total simulation time in seconds", simTime);
    cmd.AddValue("warmup", "Warm-up time to discard in seconds", warmup);
    cmd.AddValue("bursty", "Enable bursty traffic (10 Hz for 3 s every 30 s)", bursty);
    cmd.AddValue("outDir", "Output directory for CSV/XML logs", outDir);
    cmd.Parse(argc, argv);

    g_warmup = warmup;
    const uint32_t nFlows = 10;
    const uint32_t packetSize = 128;
    const double ratePps = 2.0;
    const double radioRange = 100.0;

    RngSeedManager::SetSeed(seed);
    RngSeedManager::SetRun(1);

    fs::create_directories(outDir);
    std::string modeTag = bursty ? "_bursty" : "";
    std::string prefix = outDir + "/" + protocol + "_n" + std::to_string(nNodes) +
                         "_v" + std::to_string(static_cast<int>(speed)) +
                         "_s" + std::to_string(seed) + modeTag;

    g_pktCsv.open(prefix + "_packets.csv");
    g_pktCsv << "flow_id,seq,tx_time_s,rx_time_s,delay_ms,hops\n";

    // 1. Creare noduri
    NodeContainer nodes;
    nodes.Create(nNodes);

    // 2. Mobilitate INSTALATA INAINTE de stiva de rutare (pozitii si traiectorii 100% identice)
    MobilityHelper mobility;
    ObjectFactory posFactory;
    posFactory.SetTypeId("ns3::RandomRectanglePositionAllocator");
    posFactory.Set("X", StringValue("ns3::UniformRandomVariable[Min=0.0|Max=500.0]"));
    posFactory.Set("Y", StringValue("ns3::UniformRandomVariable[Min=0.0|Max=500.0]"));
    Ptr<PositionAllocator> posAlloc = posFactory.Create()->GetObject<PositionAllocator>();
    mobility.SetPositionAllocator(posAlloc);

    if (speed <= 0.0)
    {
        mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    }
    else
    {
        std::ostringstream ssSpeed;
        ssSpeed << "ns3::ConstantRandomVariable[Constant=" << speed << "]";
        mobility.SetMobilityModel("ns3::RandomWaypointMobilityModel",
                                  "Speed",
                                  StringValue(ssSpeed.str()),
                                  "Pause",
                                  StringValue("ns3::ConstantRandomVariable[Constant=2.0]"),
                                  "PositionAllocator",
                                  PointerValue(posAlloc));
    }
    mobility.Install(nodes);
    mobility.AssignStreams(nodes, 1000);

    // 3. Wi-Fi Ad-Hoc (802.11g 6 Mbps, raza 100 m)
    YansWifiChannelHelper wifiChannel;
    wifiChannel.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
    wifiChannel.AddPropagationLoss("ns3::RangePropagationLossModel",
                                   "MaxRange",
                                   DoubleValue(radioRange));

    YansWifiPhyHelper wifiPhy;
    wifiPhy.SetChannel(wifiChannel.Create());

    WifiHelper wifi;
    wifi.SetStandard(WIFI_STANDARD_80211g);
    wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager",
                                 "DataMode",
                                 StringValue("ErpOfdmRate6Mbps"),
                                 "ControlMode",
                                 StringValue("ErpOfdmRate6Mbps"));

    WifiMacHelper wifiMac;
    wifiMac.SetType("ns3::AdhocWifiMac");

    NetDeviceContainer devices = wifi.Install(wifiPhy, wifiMac, nodes);

    // 4. Stiva IPv4 si protocolul de rutare
    InternetStackHelper internet;
    if (protocol == "AODV")
    {
        AodvHelper aodv;
        internet.SetRoutingHelper(aodv);
    }
    else if (protocol == "OLSR")
    {
        OlsrHelper olsr;
        internet.SetRoutingHelper(olsr);
    }
    else if (protocol == "DSDV")
    {
        DsdvHelper dsdv;
        internet.SetRoutingHelper(dsdv);
    }
    else
    {
        NS_FATAL_ERROR("Unknown protocol: " << protocol);
    }
    internet.Install(nodes);

    Ipv4AddressHelper ipv4;
    ipv4.SetBase("10.1.0.0", "255.255.0.0");
    Ipv4InterfaceContainer interfaces = ipv4.Assign(devices);

    Config::ConnectWithoutContext("/NodeList/*/$ns3::Ipv4L3Protocol/Tx",
                                  MakeCallback(&Ipv4TxTrace));

    // 5. 10 fluxuri CBR UDP cu perechi deterministe (sursa, destinatie) fixe per seed
    std::mt19937 rng(seed * 10007U);
    std::uniform_int_distribution<uint32_t> dist(0, nNodes - 1);
    std::vector<std::shared_ptr<FlowSender>> senders;

    double interval = 1.0 / ratePps;
    double txStopTime = simTime - 5.0; // Fereastra de 5 s la final pentru pachetele in tranzit

    for (uint32_t f = 0; f < nFlows; ++f)
    {
        uint32_t src = dist(rng);
        uint32_t dst = dist(rng);
        while (dst == src)
        {
            dst = dist(rng);
        }

        uint16_t port = 9000 + f; // Port unic per flux -> zero coliziuni de bind

        Ptr<Socket> rxSock = Socket::CreateSocket(nodes.Get(dst), UdpSocketFactory::GetTypeId());
        rxSock->SetIpRecvTtl(true);
        rxSock->Bind(InetSocketAddress(Ipv4Address::GetAny(), port));
        rxSock->SetRecvCallback(MakeBoundCallback(&RecvCbrPacket, f));

        Ptr<Socket> txSock = Socket::CreateSocket(nodes.Get(src), UdpSocketFactory::GetTypeId());
        txSock->Connect(InetSocketAddress(interfaces.GetAddress(dst), port));

        auto sender = std::make_shared<FlowSender>();
        sender->socket = txSock;
        sender->flowId = f;
        sender->seq = 0;
        sender->packetSize = packetSize;
        sender->interval = interval;
        sender->stopTime = txStopTime;
        sender->bursty = bursty;
        senders.push_back(sender);

        double startTime = 1.0 + 0.1 * f;
        Simulator::Schedule(Seconds(startTime), &SendCbrPacket, sender);
    }

    // 6. FlowMonitor (cross-check)
    FlowMonitorHelper flowmonHelper;
    Ptr<FlowMonitor> monitor = flowmonHelper.InstallAll();

    Simulator::Stop(Seconds(simTime));
    Simulator::Run();

    monitor->CheckForLostPackets();
    monitor->SerializeToXmlFile(prefix + "_flowmon.xml", true, true);
    g_pktCsv.close();

    double wallTimeSec = std::chrono::duration<double>(
                             std::chrono::steady_clock::now() - wallStart)
                             .count();

    double effectiveDur = txStopTime - warmup;
    double offeredPps = bursty ? (nFlows * (0.1 * 10.0 + 0.9 * ratePps)) : (nFlows * ratePps);
    double offeredKbps = (offeredPps * packetSize * 8.0) / 1000.0;

    std::ofstream summaryCsv(prefix + "_summary.csv");
    summaryCsv << "protocol,n_nodes,speed,seed,bursty,sim_time_s,warmup_s,effective_tx_s,"
               << "tx_packets,rx_packets,ctrl_packets,offered_load_pps,offered_load_kbps,wall_time_s\n";
    summaryCsv << protocol << "," << nNodes << "," << speed << "," << seed << ","
               << (bursty ? 1 : 0) << "," << simTime << "," << warmup << "," << effectiveDur << ","
               << g_txPacketsAfterWarmup << "," << g_rxPacketsAfterWarmup << ","
               << g_ctrlPacketsAfterWarmup << "," << offeredPps << "," << offeredKbps << ","
               << std::fixed << std::setprecision(2) << wallTimeSec << "\n";
    summaryCsv.close();

    double pdr = (g_txPacketsAfterWarmup > 0)
                     ? (100.0 * g_rxPacketsAfterWarmup / g_txPacketsAfterWarmup)
                     : 0.0;
    double nrl = (g_rxPacketsAfterWarmup > 0)
                     ? (static_cast<double>(g_ctrlPacketsAfterWarmup) / g_rxPacketsAfterWarmup)
                     : 0.0;

    std::cout << "[" << protocol << " n=" << nNodes << " v=" << speed << " s=" << seed << "] "
              << "TX=" << g_txPacketsAfterWarmup << " RX=" << g_rxPacketsAfterWarmup
              << " PDR=" << std::fixed << std::setprecision(2) << pdr << "% "
              << "CTRL=" << g_ctrlPacketsAfterWarmup << " NRL=" << nrl
              << " (" << wallTimeSec << "s)\n";

    Simulator::Destroy();
    return 0;
}
