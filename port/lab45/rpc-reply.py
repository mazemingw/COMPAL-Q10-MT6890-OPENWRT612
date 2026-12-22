"""Generate a reviewable patch for OpenWrt rpcd d99f703e. No ABI changes to rpcd plugins."""
import difflib, re, sys
from pathlib import Path

root=Path(sys.argv[1])
def save(n,t):
    p=root/n
    old=p.read_text()
    assert old!=t
    sys.stdout.writelines(difflib.unified_diff(old.splitlines(True),t.splitlines(True),'a/'+n,'b/'+n))
    p.write_text(t)

n='include/rpcd/exec.h'
save(n,(root/n).read_text().replace('int deferred_status;', '''int deferred_status;
	bool reply_queued;
	bool completing;'''))
n='exec.c'
t=(root/n).read_text()
t=t.replace('c = malloc(sizeof(*c));','c = calloc(1, sizeof(*c));')
t=t.replace('\tif (pipe(ipipe))','''	/* Never start a subprocess if its reply cannot be initialized. */
	if (blob_buf_init(&c->blob, 0) || !c->blob.head || !c->blob.buf) {
		blob_buf_free(&c->blob);
		free(c);
		return UBUS_STATUS_UNKNOWN_ERROR;
	}
	c->ipipe.fd.fd = -1;
	if (pipe(ipipe))''')
t=t.replace('		memset(c, 0, sizeof(*c));\n		blob_buf_init(&c->blob, 0);\n','')
t=t.replace('fail_ipipe:\n	free(c);','fail_ipipe:\n	blob_buf_free(&c->blob);\n	free(c);')
t=t.replace('	uloop_timeout_cancel(&c->timeout);','''	if (c->completing)
		return;
	c->completing = true;
	uloop_timeout_cancel(&c->timeout);''')
t=t.replace('	if (rv == UBUS_STATUS_OK)\n	{','''	if (!c->blob.head || !c->blob.buf || c->blob.buflen < sizeof(struct blob_attr))
		rv = UBUS_STATUS_UNKNOWN_ERROR;

	if (rv == UBUS_STATUS_OK)
	{''',1)
i=t.index('	if (c->finish_cb)\n')
j=t.index('	if (c->priv)',i)
t=t[:i]+'''	/* Detach all uloop callbacks before either plugin completion or
	 * ubus delivery. Both can re-enter the event loop. */
	ustream_free(&c->opipe.stream);
	ustream_free(&c->epipe.stream);
	if (c->opipe.fd.fd >= 0)
		close(c->opipe.fd.fd);
	if (c->epipe.fd.fd >= 0)
		close(c->epipe.fd.fd);
	if (c->ipipe.fd.fd >= 0) {
		ustream_free(&c->ipipe.stream);
		close(c->ipipe.fd.fd);
	}
	if (c->finish_cb) {
		int status = c->finish_cb(&c->blob, c->stat, c->priv);
		if (rv == UBUS_STATUS_OK)
			rv = status;
	}
	if (rv == UBUS_STATUS_OK && (!c->blob.head || !c->blob.buf))
		rv = UBUS_STATUS_UNKNOWN_ERROR;
	if (rv == UBUS_STATUS_OK)
		ubus_send_reply(c->context, &c->request, c->blob.head);
	ubus_complete_deferred_request(c->context, &c->request, rv);
	blob_buf_free(&c->blob);

'''+t[j:]
t=t.replace('	c->deferred_status = rv;', '''	if (c->completing)
		return;
	if (c->reply_queued) {
		if (c->deferred_status == UBUS_STATUS_OK)
			c->deferred_status = rv;
		return;
	}
	c->reply_queued = true;
	c->deferred_status = rv;''')
t=t.replace('	kill(c->process.pid, SIGKILL);','	if (c->process.pending)\n		kill(c->process.pid, SIGKILL);')
t=t.replace('		close(c->ipipe.fd.fd);\n	}', '		close(c->ipipe.fd.fd);\n		c->ipipe.fd.fd = -1;\n	}')
i=t.index('	close(c->opipe.fd.fd);',t.index('rpc_exec_process_cb('))
j=t.index('\n}',i)
t=t[:i]+'''	/* The child has exited. Finish after both EOF events, or let
	 * the original timeout bound inherited pipe writers. Do not
	 * poll a closed descriptor or discard pending buffered data. */
	if (c->opipe.stream.eof && c->epipe.stream.eof)
		rpc_exec_schedule_reply(c, UBUS_STATUS_OK);'''+t[j:]
save(n,t)
n='plugin.c'
t=(root/n).read_text()
i=t.index('static void\nrpc_plugin_json_array')
j=t.index('struct call_context',i)
f=t[i:j].replace('static void','static bool')
f=f.replace('\tint64_t n;', '''	int64_t n;
	bool ok;
	if (!blob || !blob->buf || !blob->head || blob->buflen < sizeof(struct blob_attr))
		return false;''')
for k in ('table','array'):
    f=f.replace(f'blobmsg_open_{k}(blob, name);\n		rpc_plugin_json_',f'blobmsg_open_{k}(blob, name);\n		if (!c) return false;\n		ok = rpc_plugin_json_')
    f=f.replace(f'blobmsg_close_{k}(blob, c);\n		break;',f'blobmsg_close_{k}(blob, c);\n		return ok;')
f=re.sub(r'(\bblobmsg_add_\w+\(blob, .*?\));',r'return \1 == 0;',f)
f=f.replace('\n		break;','').replace('\n	}\n}', '\n	}\n	return false;\n}',1)
f=f.replace('		rpc_plugin_json_element_to_blob(NULL, array_list_get_idx(a, i), blob);','		if (!rpc_plugin_json_element_to_blob(NULL, array_list_get_idx(a, i), blob)) return false;\n	return true;')
f=f.replace('		rpc_plugin_json_element_to_blob(key, val, blob);','		if (!rpc_plugin_json_element_to_blob(key, val, blob)) return false;\n	return true;')
t=t[:i]+f+t[j:]
i=t.index('	if (json_tokener_get_error(c->tok) == json_tokener_success)',t.index('rpc_plugin_call_finish_cb'))
j=t.index('	json_tokener_free(c->tok);',i)
t=t[:i]+'''	/* Bad reply state must fail this request only. Always dispose
	 * of the tokener and parsed JSON even on timeout or allocation failure. */
	if (!blob || !blob->head || !blob->buf || blob->buflen < sizeof(struct blob_attr)) {
		fprintf(stderr, "rpcd: missing plugin reply buffer, request rejected\\n");
		rv = UBUS_STATUS_UNKNOWN_ERROR;
	} else if (json_tokener_get_error(c->tok) == json_tokener_success) {
		if (!c->obj)
			rv = UBUS_STATUS_NO_DATA;
		else if (json_object_get_type(c->obj) == json_type_object)
			rv = rpc_plugin_json_object_to_blob(c->obj, blob)
				? UBUS_STATUS_OK : UBUS_STATUS_UNKNOWN_ERROR;
	}
	if (c->obj)
		json_object_put(c->obj);
'''+t[j:]
save(n,t)
