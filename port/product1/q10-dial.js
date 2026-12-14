'use strict';
'require view';
'require rpc';

var callDial = rpc.declare({ object: 'q10', method: 'dial', params: [ 'number' ] });
var callHangup = rpc.declare({ object: 'q10', method: 'hangup' });
var callStatus = rpc.declare({ object: 'q10', method: 'call_status' });

function button(label, extraClass, style) {
	var b = E('button', { 'class': 'btn cbi-button' + (extraClass ? ' ' + extraClass : ''), 'style': style || '' });
	b.appendChild(document.createTextNode(label));
	return b;
}

return view.extend({
	render: function () {
		var number = E('input', {
			'class': 'cbi-input-text',
			'type': 'text',
			'inputmode': 'tel',
			'placeholder': '手机号或固话，可不填 +86',
			'style': 'width:100%;font-size:1.5em;text-align:center;letter-spacing:0.08em'
		});

		var status = E('p', { 'class': 'cbi-section-descr' });
		status.appendChild(document.createTextNode('就绪'));

		var detail = E('pre', { 'style': 'white-space:pre-wrap;font-size:0.85em;max-height:14em;overflow:auto' });

		var audio = E('p', { 'class': 'cbi-section-descr' });
		audio.appendChild(document.createTextNode(
			'本机无麦克风与扬声器。通话音频需经基带 CCCI 音频通道（/dev/ccci_aud）桥接到浏览器，尚未接入。'));

		var pad = E('div', { 'style': 'display:grid;grid-template-columns:repeat(3,1fr);gap:0.6em;margin:1em 0' });
		[ '1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#' ].forEach(function (k) {
			var b = button(k, '', 'font-size:1.4em;padding:0.7em 0');
			b.addEventListener('click', function () { number.value += k; });
			pad.appendChild(b);
		});

		var btnDial = button('拨打', 'cbi-button-apply', 'flex:1;padding:0.8em');
		var btnHang = button('挂断', 'cbi-button-reset', 'flex:1;padding:0.8em');
		var btnClear = button('清空', '', 'flex:0 0 auto;padding:0.8em');

		var actions = E('div', { 'style': 'display:flex;gap:0.6em' });
		actions.appendChild(btnDial);
		actions.appendChild(btnHang);
		actions.appendChild(btnClear);

		btnClear.addEventListener('click', function () { number.value = ''; });

		btnDial.addEventListener('click', function () {
			if (!number.value) { status.textContent = '请先输入号码'; return; }
			status.textContent = '正在拨打 ' + number.value + ' …';
			callDial(number.value).then(function (r) {
				status.textContent = (r && r.ok) ? ('已发起呼叫：' + (r.number || number.value))
					: ('拨号失败：' + JSON.stringify(r || {}));
			}).catch(function (e) { status.textContent = '拨号失败：' + e; });
		});

		btnHang.addEventListener('click', function () {
			status.textContent = '正在挂断 …';
			callHangup().then(function () { status.textContent = '已挂断'; })
				.catch(function (e) { status.textContent = '挂断失败：' + e; });
		});

		var tick = function () {
			callStatus().then(function (r) {
				if (!r) return;
				detail.textContent = '通话状态：' + (r.status || '') +
					'\nIMS：' + (r.ims || '') +
					'\n注册：' + (r.cireg || '') +
					'\nAT+CLCC：' + (r.clcc || '');
			}).catch(function () {});
		};
		window.setInterval(tick, 4000);
		tick();

		var root = E('div', {});
		root.appendChild(E('h2', {}, '拨号盘'));
		root.appendChild(number);
		root.appendChild(pad);
		root.appendChild(actions);
		root.appendChild(status);
		root.appendChild(detail);
		root.appendChild(audio);
		return root;
	}
});
