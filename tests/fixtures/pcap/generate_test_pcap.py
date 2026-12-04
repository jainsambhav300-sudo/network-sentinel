from pathlib import Path
from scapy.all import Ether, IP, TCP, wrpcap

output = Path(__file__).parent / "network-sentinel-test.pcap"

packet = (
    Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
    / IP(src="192.0.2.10", dst="198.51.100.20")
    / TCP(sport=45678, dport=8080, flags="S", seq=1000)
)

wrpcap(str(output), [packet])
print(f"Created: {output}")
