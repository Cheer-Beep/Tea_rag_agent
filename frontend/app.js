// 自动检测 API 地址：生产环境取当前域名，本地开发回退到 localhost:9000
var API_BASE = window.location.origin || "http://localhost:9000";
var USER_ID = "tea_user_default";
var currentSessionId = "default";
// chats: 本地内存中的会话摘要映射表 { sessionId: 首条消息摘要 }
// 限制：页面刷新后丢失——当前版本不做服务端同步，待后续接入 /history API
var chats = {};

function newSessionId() {
    return "s" + Math.random().toString(36).slice(2, 10);
}

function sendQuick(text) {
    document.getElementById("user-input").value = text;
    sendMessage();
}

async function sendMessage() {
    var input = document.getElementById("user-input");
    var text = input.value.trim();
    if (!text) return;

    addMessage("user", text);
    input.value = "";

    try {
        // POST /chat 发送用户消息，后端 Agent 处理后返回完整回复
        var resp = await fetch(API_BASE + "/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_id: USER_ID,
                message: text,
                session_id: currentSessionId,
            }),
        });

        if (!resp.ok) {
            var err = await resp.json();
            throw new Error(err.detail || "请求失败");
        }

        var data = await resp.json();
        addMessage("assistant", data.response);

        if (!chats[currentSessionId] || chats[currentSessionId] === "新对话") {
            chats[currentSessionId] = text.slice(0, 20);
            renderChatList();
        }
    } catch (e) {
        addMessage("assistant", "抱歉，出了点问题：" + e.message, true);
    }
}

function addMessage(role, content) {
    var container = document.getElementById("messages");
    var div = document.createElement("div");
    div.className = "message " + role;
    div.innerHTML = content.replace(/\n/g, "<br>");
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

// 仅在前端本地管理会话列表，未调用后端 /history API
// 原因是用户通常只关注当前浏览器的会话，跨设备历史同步留给后续版本
function newChat() {
    currentSessionId = newSessionId();
    chats[currentSessionId] = "新对话";
    document.getElementById("messages").innerHTML = "";
    renderChatList();
}

function renderChatList() {
    var list = document.getElementById("chat-list");
    list.innerHTML = "";
    for (var sid in chats) {
        if (!chats.hasOwnProperty(sid)) continue;
        var div = document.createElement("div");
        div.className = "chat-item" + (sid === currentSessionId ? " active" : "");
        div.textContent = chats[sid];
        div.onclick = (function(s) {
            return function() {
                currentSessionId = s;
                document.getElementById("messages").innerHTML = "";
                addMessage("assistant", "已切换到「" + chats[s] + "」，发送消息继续对话。");
                renderChatList();
            };
        })(sid);
        list.appendChild(div);
    }
}

document.addEventListener("DOMContentLoaded", function() {
    currentSessionId = newSessionId();
    chats[currentSessionId] = "新对话";
    renderChatList();

    document.getElementById("btn-send").onclick = sendMessage;
    document.getElementById("btn-new-chat").onclick = newChat;
    document.getElementById("user-input").addEventListener("keydown", function(e) {
        if (e.key === "Enter") sendMessage();
    });
});
