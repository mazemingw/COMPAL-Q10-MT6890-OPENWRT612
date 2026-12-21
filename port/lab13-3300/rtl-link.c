/* Only run against the directly attached 0bda:8156 eth0. Leave autoneg on. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <net/if.h>
#include <unistd.h>
#include <linux/sockios.h>
#include <linux/ethtool.h>
static int sock;
static void xfer(void *data)
{
 struct ifreq ifr={0};
 strcpy(ifr.ifr_name,"eth0"); ifr.ifr_data=data;
 if(ioctl(sock,SIOCETHTOOL,&ifr)<0){perror("SIOCETHTOOL");exit(1);}
}
static void read_link(struct ethtool_cmd *c)
{
 memset(c,0,sizeof *c);c->cmd=ETHTOOL_GSET; xfer(c);
 printf("supported=%08x adv=%08x autoneg=%u speed=%d duplex=%u\n",
 c->supported,c->advertising,c->autoneg,(int)ethtool_cmd_speed(c),c->duplex);
}
int main(int argc,char **argv)
{
 struct ethtool_drvinfo info={.cmd=ETHTOOL_GDRVINFO};
 struct ethtool_cmd c;
 sock=socket(AF_INET,SOCK_DGRAM,0);
 if(sock<0)return 1;
 xfer(&info); if(strcmp(info.driver,"r8152"))return 2;
 read_link(&c);
 if(argc<2)return 0;
 if(argc!=2||strcmp(argv[1],"100")||c.autoneg!=AUTONEG_ENABLE||
    !(c.supported&ADVERTISED_100baseT_Full))return 3;
 c.cmd=ETHTOOL_SSET;
 c.advertising&=ADVERTISED_TP|ADVERTISED_Autoneg|ADVERTISED_Pause|ADVERTISED_Asym_Pause;
 c.advertising|=ADVERTISED_100baseT_Full;
 ethtool_cmd_speed_set(&c,SPEED_100); c.duplex=DUPLEX_FULL;
 xfer(&c);read_link(&c);return 0;
}
