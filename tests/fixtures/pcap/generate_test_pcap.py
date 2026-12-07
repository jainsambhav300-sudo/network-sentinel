import argparse
from pathlib import Path

from scapy.all import Ether, IP, TCP, wrpcap


DEFAULT_OUTPUT = Path(__file__).parent / "network-sentinel-test.pcap"


def generate_test_pcap(output: Path = DEFAULT_OUTPUT) -> Path:
    """Write one synthetic TCP SYN packet for the local Suricata demo."""
    packet = (
        Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
        / IP(src="192.0.2.10", dst="198.51.100.20")
        / TCP(sport=45678, dport=8080, flags="S", seq=1000)
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    wrpcap(str(output), [packet])
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic Suricata test packet capture.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="where to write the PCAP file")
    args = parser.parse_args()
    print(f"Created: {generate_test_pcap(args.output)}")


if __name__ == "__main__":
    main()
