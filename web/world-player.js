'use strict';
(function(){
const origin=window.location;
const localRemake=origin?.hostname==='[::1]'&&['18901','18902','18904','18972','18974'].includes(origin.port);
const privateRemake=origin?.protocol==='https:'&&origin.port==='18976'&&
 /^(?:10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)\d+(?:\.\d+){1,2}$/.test(origin.hostname);
const remakeOrigin=localRemake||privateRemake;
if(remakeOrigin && window.startRemake) return window.startRemake();
const main=document.querySelector("main");
main.className="remake";
main.textContent='请通过游戏服务地址打开。';
})();
