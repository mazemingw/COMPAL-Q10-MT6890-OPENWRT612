/* Only reached under QEMU virt. No physical MMIO, no network transmission. */
static int __init q19_test(void)
{
	struct sk_buff *skb, *clone = NULL, *copy = NULL;
	const struct dmad_rx_descinfo4 *t;
	const u8 bytes[] = {0x34,0x12,0x3c,0x28,0x80,0,0,0,0,0xa8,0x89,0x67};
	int rc = -EINVAL;
	skb = alloc_skb(192, GFP_KERNEL);
	if (!skb) return -ENOMEM;
	skb_reserve(skb, 32);
	skb_put_zero(skb, 64);
	if (q19_get(skb) || q19_attach(skb, 0x7fff, 15, 2) ||
	    q19_attach(skb, 1, 15, 8) || !q19_attach(skb, 0x1234, 15, 2)) goto done;
	clone = skb_clone(skb, GFP_KERNEL);
	if (!clone) goto done;
	copy = skb_copy_expand(clone, 72, 20, GFP_KERNEL);
	if (!copy) goto done;
	t = q19_get(copy);
	if (!t || memcmp(bytes,t,sizeof(bytes))) goto done;
	memcpy(copy->head,t,sizeof(bytes));
	if (FOE_IF_IDX(copy)!=42 || FOE_ENTRY_NUM(copy)!=0x1234 ||
	    FOE_AI(copy)!=HIT_UNBIND_RATE_REACH || FOE_SP(copy)!=10 ||
	    !IS_MAGIC_TAG_PROTECT_VALID_HEAD(copy)) goto done;
	skb_ext_del(copy, SKB_EXT_Q10_PPE);
	if (q19_get(copy) || !q19_get(clone)) goto done;
	pr_info("Q10 PPE Lab19: metadata selftest OK\n");
	rc = 0;
done:
	kfree_skb(copy);
	kfree_skb(clone);
	kfree_skb(skb);
	return rc;
}
