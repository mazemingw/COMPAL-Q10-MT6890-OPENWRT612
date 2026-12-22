/* Compile in the patched rpcd source tree. Exercise the actual conversion callback. */
#include "plugin.c"
#include <assert.h>
int main(void)
{
    struct blob_buf reply = {};
    for (int i = 0; i != 3; i++) {
        struct call_context ctx = { .tok = json_tokener_new() };
        char json[] = "{\"age\":1,\"ports\":[{\"up\":true}],\"rx\":4294967297}";
        assert(ctx.tok);
        rpc_plugin_call_stdout_cb(&reply, json, sizeof(json) - 1, &ctx);
        if (i == 2) assert(!blob_buf_init(&reply, 0));
        int status = rpc_plugin_call_finish_cb(i ? &reply : NULL, 0, &ctx);
        assert(status == (i == 2 ? UBUS_STATUS_OK : UBUS_STATUS_UNKNOWN_ERROR));
    }
    blob_buf_free(&reply);
    puts("PASS ARM64 missing and zeroed plugin buffer, then successful port reply");
}
