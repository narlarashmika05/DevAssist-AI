# Computer Networks Reference Notes

## OSI model
The OSI reference model has seven layers: 7 Application (HTTP, DNS, SMTP), 6 Presentation (encoding, encryption, compression), 5 Session (dialog control), 4 Transport (TCP, UDP; segments, ports), 3 Network (IP, routing; packets), 2 Data Link (Ethernet, MAC addresses, switches; frames), 1 Physical (bits on cables, radio). The TCP/IP model has four layers: Application, Transport, Internet and Link.

## TCP vs UDP
TCP is connection-oriented and reliable: it guarantees ordered delivery using sequence numbers, acknowledgements and retransmission, and provides flow control and congestion control. Used for web pages, email and file transfer. UDP is connectionless and unreliable but has low overhead and latency; used for DNS queries, video streaming, VoIP and online games.

## TCP three-way handshake
1. Client sends SYN with an initial sequence number.
2. Server replies SYN-ACK, acknowledging and sending its own sequence number.
3. Client sends ACK. The connection is established.
Connection termination uses a four-way exchange of FIN and ACK; the side that closes first waits in TIME_WAIT.

## Flow control and congestion control
Flow control prevents a fast sender from overwhelming a slow receiver, using the receiver-advertised window (sliding window). Congestion control prevents overloading the network: slow start (exponential growth of the congestion window), congestion avoidance (additive increase), and multiplicative decrease on loss; fast retransmit and fast recovery react to duplicate ACKs.

## IP addressing and subnetting
IPv4 addresses are 32 bits written as four octets (192.168.1.10). CIDR notation /24 means the first 24 bits are the network part: a /24 has 256 addresses, 254 usable hosts. Private ranges: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16. NAT maps private addresses to a public one. IPv6 addresses are 128 bits, written in hexadecimal.

## DNS
The Domain Name System translates names such as example.com into IP addresses. Resolution goes from the client's resolver to root servers, then TLD servers (.com), then the authoritative server. Results are cached according to their TTL. Record types: A (IPv4), AAAA (IPv6), CNAME (alias), MX (mail), NS (name server), TXT.

## What happens when you type a URL
The browser parses the URL, checks caches, resolves the domain through DNS, opens a TCP connection (three-way handshake), performs the TLS handshake for HTTPS, sends an HTTP request, the server responds, and the browser parses HTML, fetches CSS/JS/images and renders the page.

## HTTP and HTTPS
HTTP is a stateless request-response protocol. Methods: GET (read), POST (create), PUT (replace), PATCH (partial update), DELETE. Status codes: 2xx success (200 OK, 201 Created, 204 No Content), 3xx redirect (301, 302, 304), 4xx client error (400, 401 Unauthorized, 403 Forbidden, 404, 409 Conflict, 422, 429 Too Many Requests), 5xx server error (500, 502, 503, 504). HTTPS adds TLS encryption, server authentication via certificates and integrity. Cookies and tokens add state on top of HTTP.

## ARP, DHCP and ICMP
ARP resolves an IP address to a MAC address on the local network. DHCP automatically assigns IP address, subnet mask, gateway and DNS server (Discover, Offer, Request, Acknowledge). ICMP carries error and diagnostic messages; `ping` and `traceroute` use it.

## Network devices
A hub repeats signals to all ports (layer 1). A switch forwards frames by MAC address (layer 2). A router forwards packets between networks using IP addresses and routing tables (layer 3). A gateway connects different protocols; a firewall filters traffic by rules.

## Routing
Static routing uses manually configured routes. Dynamic routing protocols: distance vector (RIP, Bellman-Ford, hop count) and link state (OSPF, Dijkstra). BGP is the path-vector protocol that routes between autonomous systems on the Internet.

## Sockets
A socket is an endpoint identified by IP address and port. A server binds, listens and accepts connections; a client connects. Well-known ports: 20/21 FTP, 22 SSH, 25 SMTP, 53 DNS, 80 HTTP, 443 HTTPS, 3306 MySQL.
