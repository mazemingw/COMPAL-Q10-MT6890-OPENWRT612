'use strict';
'require view';
'require form';

return view.extend({
	render: function () {
		var m = new form.Map('network', 'APN 设置',
			'预置中国大陆四个运营商的 APN，用户名与密码默认同 APN；也可手填专用 APN。保存后请在基带状态页重新拨号使设置生效。');
		var s = m.section(form.NamedSection, 'cellular', 'interface', '蜂窝数据连接');
		s.addremove = false;

		var presets = [
			[ 'cmnet', '中国移动 — cmnet' ],
			[ '3gnet', '中国联通 — 3gnet' ],
			[ 'ctnet', '中国电信 — ctnet' ],
			[ 'cbnet', '中国广电 — cbnet' ]
		];

		var ao = s.option(form.Value, 'apn', 'APN');
		ao.rmempty = false;
		ao.datatype = 'and(minlength(1),maxlength(100))';
		presets.forEach(function (p) { ao.value(p[0], p[1]); });

		var o = s.option(form.ListValue, 'iptype', 'PDP 类型');
		o.value('3', 'IPv4 / IPv6'); o.value('1', 'IPv4'); o.value('2', 'IPv6'); o.default = '3';

		o = s.option(form.ListValue, 'auth', '认证');
		[ [ '0', '无' ], [ '1', 'PAP' ], [ '2', 'CHAP' ], [ '3', 'PAP / CHAP' ] ].forEach(function (p) { o.value(p[0], p[1]); });
		o.default = '0';

		var uo = s.option(form.Value, 'username', '用户名');
		var po = s.option(form.Value, 'password', '密码');
		po.password = true;

		// Selecting a carrier preset fills username and password with the same
		// APN string, which is what these mainland APNs conventionally use.
		ao.onchange = function (ev, sectionId, value) {
			for (var i = 0; i < presets.length; i++) {
				if (value === presets[i][0]) {
					uo.write(sectionId, value);
					po.write(sectionId, value);
					break;
				}
			}
		};

		return m.render().then(function (node) {
			node.appendChild(E('p', {}, E('a', { 'href': L.url('admin', 'status', 'q10') }, '打开基带状态页进行重拨')));
			return node;
		});
	}
});
