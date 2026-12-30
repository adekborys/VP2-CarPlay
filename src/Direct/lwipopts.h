/* Offline Ethernet/IPv6. The TCP profile runs on a desktop memory link only. */
#define NO_SYS 1
#define SYS_LIGHTWEIGHT_PROT 0
#define LWIP_TIMERS 0
#define LWIP_NETCONN 0
#define LWIP_SOCKET 0
#define LWIP_IPV4 0
#define LWIP_ARP 0
#define LWIP_ETHERNET 1
#define LWIP_IPV6 1
#define LWIP_IPV6_MLD 0
#define LWIP_IPV6_AUTOCONFIG 0
#define LWIP_IPV6_REASS 0
#define LWIP_IPV6_FRAG 0
#define LWIP_IPV6_DUP_DETECT_ATTEMPTS 0
#ifdef VP2_TCP_LAB
#define LWIP_TCP 1
#define LWIP_UDP 0
#define LWIP_NETIF_LOOPBACK 0
#define LWIP_SINGLE_NETIF 1
#define MEM_SIZE 32768
#define TCP_MSS 512
#else
#define LWIP_TCP 0
#define LWIP_UDP 1
#endif
#define LWIP_ICMP 0
#define LWIP_ICMP6 1
#define LWIP_STATS 0
#define LWIP_NOASSERT 1
#define MEM_ALIGNMENT 4
#define PBUF_POOL_SIZE 8
#define PBUF_POOL_BUFSIZE 1600
