/**
 * Created by Il Yeup, Ahn in KETI on 2017-02-23.
 */

/**
 * Copyright (c) 2018, OCEAN
 * All rights reserved.
 * Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:
 * 1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
 * 2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.
 * 3. The name of the author may not be used to endorse or promote products derived from this software without specific prior written permission.
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 */

var ip = require("ip");

var conf = {};
var cse = {};
var ae = {};
var cnt_arr = [];
var sub_arr = [];
var acp = {};

conf.useprotocol = 'http'; // select one for 'http' or 'mqtt' or 'coap' or 'ws'

conf.sim = 'disable'; // enable / disable

// build cse
// Mobius 서버가 돌아가는 PC의 IP를 넣는다. 라즈베리파이와 PC가 같은 공유기에 연결되어 있어야 한다.
cse.host        = 'localhost'; // 예: '192.168.0.10'
cse.port        = '7579';
cse.name        = 'Mobius';
cse.id          = '/Mobius2';
cse.mqttport    = '1883';
cse.wsport      = '7577';

// build ae
// 소리 인식 생활 알림 디지털 트윈 홈 (Sound Home)
ae.name         = 'SoundHome';

ae.id           = 'S'+ae.name;

ae.parent       = '/' + cse.name;
ae.appid        = 'sound_home';
ae.port         = '9727';
ae.bodytype     = 'json'; // select 'json' or 'xml' or 'cbor'
ae.tasport      = '3105';  // device/sound_alert.py 가 접속하는 TAS 포트

// build cnt
//  sound : 인식된 소리 이벤트 (소리 종류, 신뢰도, 발생 시각)
//  alert : 알림 상태 (none / active / acked, 중요도 등급, 표시할 방, 경보 단계)
//  stats : 소리 종류별 누적 횟수, 미확인 알림 수
var count = 0;
['sound', 'alert', 'stats'].forEach(function (name) {
    cnt_arr[count] = {};
    cnt_arr[count].parent = '/' + cse.name + '/' + ae.name;
    cnt_arr[count++].name = name;
});

// build sub
// 디바이스가 Mobius에서 알림을 받아올 일이 없으므로 구독은 만들지 않는다.
// (Minecraft 쪽 프로그램은 Mobius의 최신값(/la)을 직접 조회한다.)
count = 0;

// build acp: not complete
acp.parent = '/' + cse.name + '/' + ae.name;
acp.name = 'acp-' + ae.name;
acp.id = ae.id;


conf.usesecure  = 'disable';

if(conf.usesecure === 'enable') {
    cse.mqttport = '8883';
}

conf.cse = cse;
conf.ae = ae;
conf.cnt = cnt_arr;
conf.sub = sub_arr;
conf.acp = acp;


module.exports = conf;
