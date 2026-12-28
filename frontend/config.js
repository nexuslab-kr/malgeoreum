// 화면이 호출할 백엔드 주소. 내 컴퓨터에서 열면 로컬 서버를 씁니다.
window.MG_CONFIG = {
  apiBase: ["127.0.0.1", "localhost", ""].indexOf(location.hostname) >= 0
    ? "http://127.0.0.1:8000"
    : "https://malgeoreum.vercel.app",
};
