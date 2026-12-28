// 프로토타입 화면과 말걸음 백엔드를 잇는 연결 스크립트.
// nexus-lab.js 보다 먼저 불러오며, 화면에서는 window.MgApi 만 사용합니다.
// 백엔드는 검증만 하고 저장하지 않습니다. 이름 · 이메일 · 생년월일은 보내지 않습니다.
(function () {
  "use strict";

  var BASE = "http://127.0.0.1:8000";
  var TIMEOUT_MS = 4000;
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
    return field + ": " + detail.msg.replace(/^Value error, /, "");
  }

  var saving = false;

  // 결과: { ok, toy, errors }. 서버가 없으면 원본을 그대로 저장합니다.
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
        notify("서버에 연결할 수 없어 검증 없이 저장했어요.");
        return { ok: true, toy: toy };
      })
      .finally(function () { saving = false; });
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
    checkHealth();
    setInterval(checkHealth, 15000);
  }
  if (document.body) init();
  else document.addEventListener("DOMContentLoaded", init);
})();
