// 프로토타입 화면과 말걸음 백엔드를 잇는 연결 스크립트.
// nexus-lab.js 보다 먼저 불러오며, 화면에서는 window.MgApi 만 사용합니다.
// 백엔드는 검증만 하고 저장하지 않습니다. 이름 · 이메일 · 생년월일은 보내지 않습니다.
(function () {
  "use strict";

  var BASE = (window.MG_CONFIG && window.MG_CONFIG.apiBase) || "http://127.0.0.1:8000";
  var IS_LOCAL = /^https?:\/\/(127\.0\.0\.1|localhost)(:|\/|$)/.test(BASE);
  var SERVER_NAME = IS_LOCAL ? "이 컴퓨터의 말걸음 서버" : "서울에 있는 Vercel 서버";
  // 배포 서버는 첫 호출이 느릴 수 있습니다.
  var TIMEOUT_MS = 10000;
  var HEALTH_INTERVAL_MS = 60000;
  var HESITATION_MS = 3000;

  // ----- 화면 알림 -----------------------------------------------------------

  var badge, toast, toastTimer;

  function box(css) {
    var el = document.createElement("div");
    el.setAttribute("role", "status");
    el.style.cssText =
      "position:fixed;right:12px;z-index:9999;padding:6px 12px;border-radius:6px;" +
      "font-size:12px;background:#222;color:#fff;max-width:320px;pointer-events:none;" + css;
    document.body.appendChild(el);
    return el;
  }

  function notify(message) {
    if (!toast) toast = box("bottom:48px;");
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.hidden = true; }, 6000);
  }

  function setStatus(health) {
    if (!badge) badge = box("bottom:12px;opacity:.85;");
    badge.textContent = health
      ? "서버 연결됨" + (health.llm_mode === "dry_run" ? " · AI 모의 모드" : "")
      : "서버 연결 안 됨";
    badge.style.background = health ? "#1f6f43" : "#8a2b28";
  }

  // ----- 통신 ----------------------------------------------------------------

  function request(path, body) {
    var controller = new AbortController();
    var timer = setTimeout(function () { controller.abort(); }, TIMEOUT_MS);
    var options = { signal: controller.signal };
    if (body) {
      options.method = "POST";
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(body);
    }
    return fetch(BASE + path, options)
      .then(function (response) {
        return response.json().then(function (data) {
          return { status: response.status, data: data };
        });
      })
      .finally(function () { clearTimeout(timer); });
  }

  function checkHealth() {
    request("/health")
      .then(function (r) { setStatus(r.status === 200 ? r.data : null); })
      .catch(function () { setStatus(null); });
  }

  // ----- UUID ----------------------------------------------------------------

  function uuid() {
    // randomUUID는 보안 연결(https, localhost)에서만 쓸 수 있어 대체 방법을 둡니다.
    if (crypto.randomUUID) return crypto.randomUUID();
    return "10000000-1000-4000-8000-100000000000".replace(/[018]/g, function (c) {
      return (c ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (c / 4)))).toString(16);
    });
  }

  // 화면의 문자열 id마다 UUID를 하나씩 정해 두고 다시 씁니다.
  function uuidFor(key) {
    var store = "mg.uuid." + key;
    try {
      var saved = localStorage.getItem(store);
      if (saved) return saved;
      var created = uuid();
      localStorage.setItem(store, created);
      return created;
    } catch (error) {
      return uuid();
    }
  }

  function accountKey() {
    try {
      return JSON.parse(localStorage.getItem("nexus.session")) || "guest";
    } catch (error) {
      return "guest";
    }
  }

  // ----- 맞춤 교구 검증 ------------------------------------------------------

  // 교구의 모든 문구를 matching 형식에 담아 검사합니다. (보기는 2~4개)
  function buildPayloads(toy) {
    var words = [];
    toy.items.forEach(function (item) {
      [item.word, item.group].forEach(function (word) {
        if (word && words.indexOf(word) === -1) words.push(word);
      });
    });
    var descriptions = toy.desc.match(/[\s\S]{1,100}/g) || ["설명"];
    var chunks = [];
    for (var i = 0; i < words.length; i += 4) {
      // 마지막 묶음이 1개면 앞의 낱말을 함께 보냅니다.
      chunks.push(words.slice(words.length - i === 1 && i > 0 ? i - 1 : i, i + 4));
    }
    var total = Math.max(chunks.length, descriptions.length);
    var payloads = [];
    for (var n = 0; n < total; n += 1) {
      var chunk = chunks[n] || chunks[0];
      var choices = chunk.map(function (word, k) { return { id: "c" + k, label: word }; });
      payloads.push({
        words: chunk,
        description: n < descriptions.length ? n : null,
        body: {
          template_type: "matching",
          title: toy.title,
          instruction: (descriptions[n] || descriptions[0]).trim() || "설명",
          difficulty: choices.length - 1,
          target: { id: "target", label: chunk[0] },
          choices: choices,
          answer_index: 0,
        },
      });
    }
    return { payloads: payloads, descriptions: descriptions };
  }

  function describeError(detail) {
    var field = detail.loc.indexOf("title") >= 0 ? "교구 이름"
      : detail.loc.indexOf("instruction") >= 0 ? "설명"
      : "낱말 · 분류 이름";
    if (detail.type === "string_too_long") return field + "이(가) 너무 길어요.";
    // 서버 메시지에는 금지어가 그대로 들어 있어 화면에 옮기지 않습니다.
    if (detail.msg.indexOf("비진단 원칙") >= 0) {
      return field + "에 사용할 수 없는 표현이 있어요. 아이의 상태를 평가하거나 의료를 뜻하는 말은 빼 주세요.";
    }
    return field + "을(를) 다시 확인해 주세요.";
  }

  var saving = false;

  // 결과: { ok, toy, errors }. 검증하지 못하면 저장하지 않습니다.
  function validateToy(toy) {
    if (saving) return Promise.resolve({ ok: false, errors: ["저장하는 중이에요."] });
    saving = true;
    var built = buildPayloads(toy);
    return Promise.all(built.payloads.map(function (p) {
      return request("/api/v1/toys/validate", p.body);
    }))
      .then(function (responses) {
        var errors = [];
        responses.forEach(function (r) {
          if (r.status === 200) return;
          var details = (r.data.error && r.data.error.details) || [];
          var messages = details.length ? details.map(describeError) : ["검증에 실패했어요."];
          messages.forEach(function (m) {
            if (errors.indexOf(m) === -1) errors.push(m);
          });
        });
        if (errors.length) return { ok: false, errors: errors };

        var replaced = {};
        var substituted = false;
        var title = toy.title;
        var descriptions = built.descriptions.slice();
        responses.forEach(function (r, n) {
          var payload = built.payloads[n];
          var config = r.data.config;
          title = config.title;
          config.choices.forEach(function (choice, k) {
            replaced[payload.words[k]] = choice.label;
          });
          if (payload.description !== null) descriptions[payload.description] = config.instruction;
          if (r.data.substituted_keywords.length) substituted = true;
        });
        if (!substituted) {
          notify("교구 문구 검증을 마쳤어요.");
          return { ok: true, toy: toy };
        }

        var items = toy.items.map(function (item) {
          var next = Object.assign({}, item, { word: replaced[item.word] });
          if (item.group) next.group = replaced[item.group];
          return next;
        });
        var unique = new Set(items.map(function (item) { return item.word; }));
        if (unique.size !== items.length) {
          return { ok: false, errors: ["캐릭터 이름을 바꾸면 같은 낱말이 생겨요. 낱말을 고쳐 주세요."] };
        }
        notify("캐릭터 이름을 일반 표현으로 바꿔 저장했어요.");
        return {
          ok: true,
          toy: Object.assign({}, toy, { title: title, desc: descriptions.join(""), items: items }),
        };
      })
      .catch(function () {
        return { ok: false, errors: ["서버에 연결할 수 없어 저장하지 않았어요. 연결한 뒤 다시 눌러 주세요."] };
      })
      .finally(function () { saving = false; });
  }

  // ----- 보호자 동의 ---------------------------------------------------------

  var CONSENT_VERSION = "v2";
  var consentButton, consentDialog;

  function consentKey() {
    return "mg.consent." + accountKey();
  }

  function hasConsent() {
    try {
      var saved = JSON.parse(localStorage.getItem(consentKey()));
      return Boolean(saved && saved.version === CONSENT_VERSION && saved.guardianAt && saved.sensitiveAt);
    } catch (error) {
      return false;
    }
  }

  function updateConsentButton() {
    if (!consentButton) return;
    // 다른 화면의 글자를 가리지 않도록 놀이 화면에서만 보여 줍니다.
    consentButton.hidden = accountKey() === "guest" || location.hash.indexOf("#/play/") !== 0;
    consentButton.textContent = hasConsent() ? "기록 확인 동의함" : "기록 확인 동의 필요";
  }

  function openConsent() {
    var boxes = consentDialog.querySelectorAll("input");
    var agreed = hasConsent();
    boxes[0].checked = agreed;
    boxes[1].checked = agreed;
    consentDialog.showModal();
  }

  // 두 항목을 모두 체크해야 동의로 저장합니다. 하나라도 해제하면 철회합니다.
  function saveConsent() {
    var boxes = consentDialog.querySelectorAll("input");
    try {
      if (boxes[0].checked && boxes[1].checked) {
        var now = new Date().toISOString();
        localStorage.setItem(consentKey(), JSON.stringify({
          version: CONSENT_VERSION, guardianAt: now, sensitiveAt: now,
        }));
      } else {
        localStorage.removeItem(consentKey());
      }
    } catch (error) {
      notify("동의 상태를 저장할 수 없어 기록을 보내지 않아요.");
    }
    consentDialog.close();
    updateConsentButton();
  }

  function createConsent() {
    consentButton = document.createElement("button");
    consentButton.type = "button";
    consentButton.style.cssText =
      "position:fixed;left:12px;bottom:12px;z-index:9999;padding:6px 12px;border:1px solid #ccc;" +
      "border-radius:6px;background:#fff;color:#222;font-size:12px;cursor:pointer;";
    consentButton.addEventListener("click", openConsent);

    consentDialog = document.createElement("dialog");
    consentDialog.style.cssText =
      "margin:auto;width:min(440px,90vw);padding:24px;border:0;border-radius:12px;" +
      "font-size:14px;line-height:1.6;word-break:keep-all;";
    consentDialog.innerHTML =
      '<h2 style="margin:0 0 8px;font-size:18px">놀이 기록 확인 동의</h2>' +
      "<p>놀이를 마치면 반응 시간, 오답, 힌트 사용 기록을 " + SERVER_NAME + "로 보내 형식을 확인해요. " +
      "이름과 생년월일은 보내지 않고, 서버에 저장하지 않아요. 동의하지 않아도 놀이와 리포트는 쓸 수 있어요.</p>" +
      '<label style="display:flex;gap:8px;margin-top:14px"><input type="checkbox">' +
      "<span>[필수] 아이의 법정대리인이며 아동 정보 처리에 동의합니다.</span></label>" +
      '<label style="display:flex;gap:8px;margin-top:8px"><input type="checkbox">' +
      "<span>[필수] 발달 관련 놀이 기록(민감정보) 처리에 동의합니다.</span></label>" +
      '<div style="display:flex;justify-content:flex-end;gap:8px;margin-top:18px">' +
      '<button type="button" class="btn btn--outline">닫기</button>' +
      '<button type="button" class="btn btn--primary">저장</button></div>';
    var buttons = consentDialog.querySelectorAll("button");
    buttons[0].addEventListener("click", function () { consentDialog.close(); });
    buttons[1].addEventListener("click", saveConsent);

    document.body.appendChild(consentButton);
    document.body.appendChild(consentDialog);
    window.addEventListener("hashchange", updateConsentButton);
    updateConsentButton();
  }

  // ----- 놀이 터치 기록 ------------------------------------------------------

  var play = null;

  function start() {
    play = { sessionId: uuid(), startedAt: new Date(), steps: {} };
  }

  function step(index) {
    if (!play.steps[index]) {
      play.steps[index] = { first: null, last: 0, wrong: [], wrongCount: 0, hints: 0, correct: false };
    }
    return play.steps[index];
  }

  function hint(index) {
    if (play) step(index).hints += 1;
  }

  function tap(index, options, picked, answer, elapsed) {
    if (!play) return;
    var current = step(index);
    var ms = Math.min(Math.max(Math.round(elapsed), 0), 3600000);
    var keys = options.map(function (option) { return option.key; });
    if (current.first === null) current.first = ms;
    current.last = ms;
    if (picked === answer) {
      current.correct = true;
      return;
    }
    current.wrongCount += 1;
    if (current.wrong.length < 50) {
      current.wrong.push({
        selected_index: keys.indexOf(picked),
        expected_index: keys.indexOf(answer),
        elapsed_ms: ms,
      });
    }
  }

  function soundMode(voice) {
    if (!voice.enabled && !voice.effects) return "silent";
    return voice.volume < 0.5 ? "low" : "normal";
  }

  function finish(toyId, voice) {
    if (!play) return;
    var done = play;
    play = null;
    if (!hasConsent()) {
      notify("동의하지 않아 터치 기록을 서버로 보내지 않았어요.");
      return;
    }
    var account = accountKey();
    var toyUuid = uuidFor("toy." + account + "." + toyId);
    var logs = Object.keys(done.steps).map(function (key) {
      var s = done.steps[key];
      return {
        toy_id: toyUuid,
        sequence_no: Number(key),
        first_touch_ms: s.first,
        hesitation_count: s.first > HESITATION_MS ? 1 : 0,
        wrong_attempts: s.wrongCount,
        wrong_pattern_json: s.wrong,
        hint_level: Math.min(s.hints, 3),
        focus_duration_sec: Math.min(s.last / 1000, 3600),
        is_correct: s.correct,
      };
    });
    if (!logs.length) return;
    request("/api/v1/sessions/touch-logs/validate", {
      session_id: done.sessionId,
      child_id: uuidFor("child." + account),
      sound_env_mode: soundMode(voice),
      started_at: done.startedAt.toISOString(),
      ended_at: new Date().toISOString(),
      logs: logs,
    })
      .then(function (r) {
        notify(r.status === 200
          ? "터치 기록 " + r.data.accepted_count + "건을 서버에서 확인했어요. (서버에는 저장하지 않아요)"
          : "터치 기록 형식이 서버 검증을 통과하지 못했어요.");
      })
      .catch(function () {
        notify("서버에 연결할 수 없어 터치 기록을 확인하지 못했어요.");
      });
  }

  window.MgApi = { validateToy: validateToy, start: start, hint: hint, tap: tap, finish: finish };

  function init() {
    createConsent();
    function checkIfVisible() {
      if (!document.hidden) checkHealth();
    }
    checkHealth();
    setInterval(checkIfVisible, HEALTH_INTERVAL_MS);
    document.addEventListener("visibilitychange", checkIfVisible);
  }
  if (document.body) init();
  else document.addEventListener("DOMContentLoaded", init);
})();
