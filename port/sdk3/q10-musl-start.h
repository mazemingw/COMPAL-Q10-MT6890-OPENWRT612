/* Minimal AArch64 crt entry linked against the device's supplied musl libc. */
int main(int,char **);
extern int __libc_start_main(int (*)(int,char **),int,char **,void (*)(void),void (*)(void),void (*)(void));
__asm__(".global _start\n_start:\n mov x0,sp\n b q10_start_c\n");
void q10_start_c(long *p) { __libc_start_main(main,(int)p[0],(char **)(p+1),0,0,0);__builtin_unreachable(); }
