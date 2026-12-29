const $ = (id) => document.getElementById(id);
let roomCode = "", hostToken = "", playerToken = "", isHost = false, socket = null, currentState = null, hasAnswered = false;

function toast(message) {
  const el = $("toast"); el.textContent = message; el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 2600);
}
async function api(url, body) {
  const response = await fetch(url, {method: body ? "POST" : "GET", headers: {"Content-Type":"application/json"}, body: body ? JSON.stringify(body) : undefined});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
function showGame(code) {
  roomCode = code; $("home").classList.add("hidden"); $("game").classList.remove("hidden");
  $("roomTitle").innerHTML = `ROOM <em>${code}</em>`; $("codeDisplay").textContent = code;
  if (socket) socket.disconnect();
  socket = io(); socket.on("connect", () => socket.emit("join_room", {code}));
  socket.on("game_update", render);
}
async function createGame() {
  try {
    const data = await api("/api/rooms", {nickname: $("hostName").value.trim() || "Host"});
    hostToken = data.host_token; playerToken = data.player_token; isHost = true;
    sessionStorage.setItem("bb_host", hostToken); sessionStorage.setItem("bb_player", playerToken);
    showGame(data.code); render(data.state);
  } catch(e) { toast(e.message); }
}
async function joinGame() {
  try {
    const code = $("roomCode").value.trim().toUpperCase();
    if (code.length !== 6) throw new Error("Enter the 6-character room code.");
    const data = await api(`/api/rooms/${code}/join`, {nickname: $("joinName").value.trim()});
    playerToken = data.player_token; isHost = false; sessionStorage.setItem("bb_player", playerToken);
    showGame(code); render(data.state);
  } catch(e) { toast(e.message); }
}
function render(state) {
  if (!state) return; currentState = state;
  $("playerCount").textContent = state.players.length;
  $("players").innerHTML = state.players.map(p => `<span class="player-chip">${escapeHtml(p.nickname)}</span>`).join("");
  $("lobby").classList.toggle("hidden", state.status !== "lobby");
  $("quiz").classList.toggle("hidden", state.status !== "playing");
  $("results").classList.toggle("hidden", state.status !== "finished");
  $("startBtn").classList.toggle("hidden", !isHost || state.status !== "lobby");
  $("hostHint").textContent = isHost ? "You're the host. Start when your team is ready." : "The host will start the game when everyone is in.";
  if (state.status === "playing") renderQuiz(state);
  if (state.status === "finished") {
    $("finalBoard").innerHTML = state.players.map((p,i)=>`<div class="leader-row"><span class="rank">${String(i+1).padStart(2,"0")}</span><span class="leader-name">${escapeHtml(p.nickname)}</span><span class="score">${p.score} pts</span></div>`).join("");
  }
}
function renderQuiz(state) {
  const round = state.round_index + 1;
  $("roundLabel").textContent = `ROUND ${round} / ${state.total_rounds}`;
  $("answeredLabel").textContent = `${state.answered_count} / ${state.players.length} answered`;
  $("progressBar").style.width = `${round/state.total_rounds*100}%`;
  if (!state.question) return;
  $("questionText").textContent = state.question.q;
  const options = $("options");
  const existing = options.dataset.round === String(state.round_index);
  if (!existing) { hasAnswered = false; options.dataset.round = String(state.round_index); }
  options.innerHTML = state.question.options.map((opt,i)=>`<button class="option" data-choice="${i}" ${hasAnswered || state.reveal ? "disabled":""}>${String.fromCharCode(65+i)}. ${escapeHtml(opt)}</button>`).join("");
  options.querySelectorAll("button").forEach(btn => btn.addEventListener("click", () => answer(Number(btn.dataset.choice), btn)));
  $("answerFeedback").textContent = state.reveal ? `Correct answer: ${state.question.options[state.correct_answer]}` : (hasAnswered ? "Answer submitted. Waiting for the rest of the team…" : "Choose your answer.");
  $("nextBtn").classList.toggle("hidden", !(isHost && state.reveal));
  if (state.reveal) {
    options.querySelectorAll("button").forEach((btn)=> {
      const index = Number(btn.dataset.choice);
      if (index === state.correct_answer) btn.classList.add("correct");
      btn.disabled = true;
    });
  }
}
async function answer(choice, button) {
  if (hasAnswered) return;
  hasAnswered = true; button.classList.add("selected");
  $("options").querySelectorAll("button").forEach(b=>b.disabled=true);
  $("answerFeedback").textContent = "Answer submitted. Waiting for the rest of the team…";
  try { await api(`/api/rooms/${roomCode}/answer`, {player_token:playerToken, choice}); }
  catch(e) { hasAnswered = false; toast(e.message); }
}
function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

$("createBtn").addEventListener("click", createGame);
$("joinBtn").addEventListener("click", joinGame);
$("roomCode").addEventListener("input", e => e.target.value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g,"").slice(0,6));
$("copyCode").addEventListener("click", async () => { try { await navigator.clipboard.writeText(roomCode); toast("Room code copied!"); } catch { toast(`Room code: ${roomCode}`); }});
$("startBtn").addEventListener("click", async () => { try { await api(`/api/rooms/${roomCode}/start`, {host_token:hostToken}); } catch(e) { toast(e.message); }});
$("nextBtn").addEventListener("click", async () => { try { await api(`/api/rooms/${roomCode}/next`, {host_token:hostToken}); } catch(e) { toast(e.message); }});
