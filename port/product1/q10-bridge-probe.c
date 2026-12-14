/* Test-only netlink bridge creation using the attributes netifd requires. */
#include <errno.h>
#include <net/if.h>
#include <linux/rtnetlink.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
struct request { struct nlmsghdr n; struct ifinfomsg i; char data[512]; };
static struct rtattr *attribute(struct request *q,int type,const void *data,int len)
{
 struct rtattr *a=(void *)((char *)q+NLMSG_ALIGN(q->n.nlmsg_len));
 a->rta_type=type;a->rta_len=RTA_LENGTH(len);
 if(len)memcpy(RTA_DATA(a),data,len);
 q->n.nlmsg_len=NLMSG_ALIGN(q->n.nlmsg_len)+RTA_ALIGN(a->rta_len);return a;
}
int main(void)
{
 struct request q={0};struct sockaddr_nl to={.nl_family=AF_NETLINK};
 unsigned char off=0;char response[4096];int s=socket(AF_NETLINK,SOCK_RAW,NETLINK_ROUTE);
 if(s<0){perror("netlink socket");return 1;}
 q.n.nlmsg_len=NLMSG_LENGTH(sizeof(q.i));q.n.nlmsg_type=RTM_NEWLINK;
 q.n.nlmsg_flags=NLM_F_REQUEST|NLM_F_ACK|NLM_F_CREATE|NLM_F_EXCL;q.n.nlmsg_seq=1;
 q.i.ifi_family=AF_UNSPEC;q.i.ifi_flags=IFF_UP;q.i.ifi_change=IFF_UP;
 attribute(&q,IFLA_IFNAME,"q10brcheck",11);
 struct rtattr *info=attribute(&q,IFLA_LINKINFO|NLA_F_NESTED,NULL,0);
 attribute(&q,IFLA_INFO_KIND,"bridge",7);
 struct rtattr *data=attribute(&q,IFLA_INFO_DATA|NLA_F_NESTED,NULL,0);
 attribute(&q,IFLA_BR_VLAN_FILTERING,&off,sizeof(off));
 attribute(&q,IFLA_BR_MCAST_SNOOPING,&off,sizeof(off));
 data->rta_len=(char *)&q+q.n.nlmsg_len-(char *)data;
 info->rta_len=(char *)&q+q.n.nlmsg_len-(char *)info;
 if(sendto(s,&q,q.n.nlmsg_len,0,(void *)&to,sizeof(to))<0){perror("send bridge");return 1;}
 int n=recv(s,response,sizeof(response),0);
 if(n<0){perror("recv bridge");return 1;}
 struct nlmsghdr *h=(void *)response;
 if(h->nlmsg_type!=NLMSG_ERROR){fputs("missing netlink ACK\n",stderr);return 1;}
 struct nlmsgerr *e=NLMSG_DATA(h);
 if(e->error){errno=-e->error;perror("bridge vlan_filtering=0 mcast_snooping=0");return 1;}
 close(s);s=socket(AF_INET,SOCK_DGRAM,0);struct ifreq r={0};
 strcpy(r.ifr_name,"q10brcheck");
 if(ioctl(s,SIOCGIFFLAGS,&r)<0||!(r.ifr_flags&IFF_UP)){perror("bridge flags");return 1;}
 close(s);puts("Q10_BRIDGE_VLAN_SETUP_PASS");return 0;
}
