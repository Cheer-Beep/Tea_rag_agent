// --- 核心状态与配置 ---
const API_BASE = window.location.origin || "http://localhost:8000";
const USER_ID = "tea_user_default";
let currentSessionId = "default";
let chats = {};
let isChatActive = false;
let isWaiting = false;

// DOM 元素引用
const UI = {
    bgGlow: document.getElementById('bg-glow'),
    welcomeView: document.getElementById('welcome-view'),
    chatView: document.getElementById('chat-view'),
    input: document.getElementById('main-input'),
    sendBtn: document.getElementById('send-btn'),
    scrollContainer: document.getElementById('scroll-container'),
    tiltCards: document.querySelectorAll('.tilt-card'),
    drawer: document.getElementById('sidebar-drawer'),
    overlay: document.getElementById('sidebar-overlay'),
    chatList: document.getElementById('chat-list')
};

// --- 侧边栏与会话管理 ---
function newSessionId() {
    return "s" + Math.random().toString(36).slice(2, 10);
}

function toggleSidebar() {
    const isOpen = UI.drawer.classList.contains('open');
    if (isOpen) {
        UI.drawer.classList.remove('open');
        UI.overlay.classList.remove('show');
    } else {
        UI.drawer.classList.add('open');
        UI.overlay.classList.add('show');
    }
}

async function deleteChat(sid, label) {
    if (!confirm('确定删除对话「' + label + '」吗？此操作不可撤销。')) return;
    try {
        await fetch(`${API_BASE}/history/${USER_ID}/${sid}`, { method: 'DELETE' });
        delete chats[sid];
        if (currentSessionId === sid) { handleNewChat(); }
        renderChatList();
    } catch(e) { console.error('删除对话失败:', e); }
}

function renderChatList() {
    UI.chatList.innerHTML = "";
    const sids = Object.keys(chats).reverse();
    for (const sid of sids) {
        const label = chats[sid];
        const row = document.createElement("div");
        row.className = "flex items-center gap-1 px-4";
        const div = document.createElement("div");
        div.className = "chat-item flex-1" + (sid === currentSessionId ? " active" : "");
        div.textContent = label;
        div.onclick = async () => {
            if (currentSessionId === sid) return;
            currentSessionId = sid;
            UI.chatView.innerHTML = '';
            switchToChatView();
            renderChatList();
            toggleSidebar();
            // 从后端加载该会话的历史消息
            try {
                var resp = await fetch(`${API_BASE}/chat/${USER_ID}/${sid}`);
                var data = await resp.json();
                if (data.messages) {
                    for (var m of data.messages) {
                        if (m.role === 'user') appendUserMessage(m.content);
                        else addAIMessage(m.content);
                    }
                }
            } catch(e) { console.error('加载历史消息失败:', e); }
        };
        row.appendChild(div);
        // 删除按钮
        var delBtn = document.createElement("button");
        delBtn.className = "text-[#86868b] hover:text-red-400 text-xs px-1";
        delBtn.textContent = '✕';
        delBtn.onclick = function(s, l) { return function(e) { e.stopPropagation(); deleteChat(s, l); }; }(sid, label);
        row.appendChild(delBtn);
        UI.chatList.appendChild(row);
    }
}

// 从后端加载品鉴笔记列表
async function loadNotes() {
    var list = document.getElementById('notes-list');
    list.innerHTML = '<div class="text-[#86868b] text-xs px-4 py-2">加载中...</div>';
    try {
        var resp = await fetch(`${API_BASE}/notes/${USER_ID}`);
        var data = await resp.json();
        list.innerHTML = '';
        if (data.notes && data.notes.length > 0) {
            for (var i = 0; i < data.notes.length; i++) {
                var n = data.notes[i];
                var row = document.createElement('div');
                row.className = 'flex items-center gap-1 px-1';
                var div = document.createElement('div');
                div.className = 'chat-item text-xs flex-1';
                div.textContent = (n.date || '') + ' ' + (n.tea_name || '');
                div.title = n.content ? n.content.slice(0, 100) : '';
                div.onclick = function(note) { return function() {
                    document.getElementById('note-modal-content').innerHTML = DOMPurify.sanitize(marked.parse(note.content));
                    document.getElementById('note-modal').classList.remove('hidden');
                }; }(n);
                row.appendChild(div);
                // 删除按钮（二次确认）
                var delBtn = document.createElement('button');
                delBtn.className = 'text-[#86868b] hover:text-red-400 text-xs px-1';
                delBtn.textContent = '✕';
                delBtn.onclick = function(noteId) { return function(e) {
                    e.stopPropagation();
                    if (!confirm('确定删除这条品鉴笔记吗？此操作不可撤销。')) return;
                    fetch(`${API_BASE}/notes/${USER_ID}/${noteId}`, { method: 'DELETE' })
                        .then(function() { loadNotes(); })
                        .catch(function(err) { console.error('删除笔记失败:', err); });
                }; }(n.id);
                row.appendChild(delBtn);
                list.appendChild(row);
            }
        } else {
            list.innerHTML = '<div class="text-[#86868b] text-xs px-4 py-2">暂无笔记</div>';
        }
    } catch(e) {
        list.innerHTML = '<div class="text-[#86868b] text-xs px-4 py-2">加载失败</div>';
        console.error('加载品鉴笔记失败:', e);
    }
}

// 从后端加载历史会话列表
async function loadHistory() {
    var listEl = document.getElementById('chat-list');
    if (!listEl) { console.error('chat-list 元素不存在'); return; }
    try {
        var resp = await fetch(`${API_BASE}/history/${USER_ID}`);
        var data = await resp.json();
        var count = data.sessions ? data.sessions.length : 0;
        // 在侧边栏顶部显示调试信息，确认请求已发出
        listEl.setAttribute('data-loaded', count);
        if (count > 0) {
            for (var i = 0; i < data.sessions.length; i++) {
                var s = data.sessions[i];
                if (!chats[s.session_id]) {
                    chats[s.session_id] = s.summary || '历史对话';
                }
            }
        }
        renderChatList();
    } catch (e) {
        listEl.setAttribute('data-error', '1');
        renderChatList();
    }
}

function handleNewChat() {
    currentSessionId = newSessionId();
    chats[currentSessionId] = "新茶话";
    UI.chatView.innerHTML = "";
    renderChatList();

    // 切换回主视图：显示大卡片，隐藏紧凑芯片
    isChatActive = false;
    UI.chatView.classList.remove('active');
    document.getElementById('quick-chips').classList.add('hidden');
    UI.welcomeView.style.display = 'flex';
    setTimeout(() => {
        UI.welcomeView.classList.remove('view-hidden');
    }, 50);

    if(UI.drawer.classList.contains('open')) toggleSidebar();
}

// 事件绑定: 侧边栏
var btnMenu = document.getElementById('btn-menu');
var btnClose = document.getElementById('close-sidebar');
var btnNewChatTop = document.getElementById('btn-new-chat-top');
var btnNewChatSidebar = document.getElementById('btn-new-chat-sidebar');
if (btnMenu) btnMenu.onclick = toggleSidebar;
if (btnClose) btnClose.onclick = toggleSidebar;
if (UI.overlay) UI.overlay.onclick = toggleSidebar;
if (btnNewChatTop) btnNewChatTop.onclick = handleNewChat;
if (btnNewChatSidebar) btnNewChatSidebar.onclick = handleNewChat;
document.getElementById('btn-load-notes') && (document.getElementById('btn-load-notes').onclick = loadNotes);
document.getElementById('btn-clear-all') && (document.getElementById('btn-clear-all').onclick = async function(){
    if (!confirm('确定清空全部历史对话吗？此操作不可撤销。')) return;
    try {
        await fetch(`${API_BASE}/history/${USER_ID}`, { method: 'DELETE' });
        chats = {};
        handleNewChat();
        renderChatList();
    } catch(e) { console.error('清空历史失败:', e); }
});

// --- 核心交互动画：背景光效跟随鼠标 ---
document.addEventListener('mousemove', (e) => {
    if (!UI.bgGlow) return;
    UI.bgGlow.style.setProperty('--mouse-x', `${e.clientX}px`);
    UI.bgGlow.style.setProperty('--mouse-y', `${e.clientY}px`);
});

// --- 核心交互动画：3D 卡片倾斜效果 ---
UI.tiltCards.forEach(card => {
    card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        
        card.style.setProperty('--card-mouse-x', `${x}px`);
        card.style.setProperty('--card-mouse-y', `${y}px`);

        const centerX = rect.width / 2;
        const centerY = rect.height / 2;
        const rotateX = ((y - centerY) / centerY) * -10;
        const rotateY = ((x - centerX) / centerX) * 10;

        card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale3d(1.02, 1.02, 1.02)`;
    });

    card.addEventListener('mouseleave', () => {
        card.style.transform = `perspective(1000px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)`;
    });
});

// --- 输入框自动变高 ---
UI.input.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight < 128 ? this.scrollHeight : 128) + 'px';
});

// --- 消息发送相关逻辑 ---
window.fillAndSend = function(text) {
    UI.input.value = text;
    UI.input.style.height = 'auto';
    handleSend();
};

UI.input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!isWaiting) handleSend();
    }
});
UI.sendBtn.addEventListener('click', () => {
    if (!isWaiting) handleSend();
});

function switchToChatView() {
    if (!isChatActive) {
        isChatActive = true;
        UI.welcomeView.classList.add('view-hidden');
        // 隐藏大卡片，显示紧凑芯片
        document.getElementById('quick-chips').classList.remove('hidden');
        setTimeout(() => {
            UI.welcomeView.style.display = 'none';
            UI.chatView.classList.add('active');
        }, 300);
    }
}

async function handleSend() {
    const text = UI.input.value.trim();
    if (!text) return;

    switchToChatView();

    UI.input.value = '';
    UI.input.style.height = 'auto';
    UI.input.blur();
    isWaiting = true;
    updateBtnState();

    // 渲染用户消息
    appendUserMessage(text);
    
    // 首次对话自动命名
    if (!chats[currentSessionId] || chats[currentSessionId] === "新茶话") {
        chats[currentSessionId] = text.slice(0, 15);
        renderChatList();
    }

    // 准备 AI 消息容器及思考动画
    const aiContainer = createAIMessageContainer();
    const thinkingContainer = aiContainer.querySelector('.thinking-panel');
    const answerContainer = aiContainer.querySelector('.bubble-ai');
    
    // 显示思考状态
    appendThinkStep(thinkingContainer, '思考中...', false);

    // API 请求调用
    try {
        const resp = await fetch(`${API_BASE}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_id: USER_ID,
                message: text,
                session_id: currentSessionId,
                city: document.getElementById('user-city-input')?.value || '北京',
            }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || "请求失败");
        }

        const data = await resp.json();
        
        // 结束思考状态
        finishThinking(thinkingContainer);

        // 流式打字机效果渲染回复
        await typeWriterRender(answerContainer, data.response);

    } catch (e) {
        finishThinking(thinkingContainer);
        answerContainer.classList.remove('hidden');
        answerContainer.innerHTML = `<span class="text-red-400"><i class="ph ph-warning-circle inline-block mr-1"></i>抱歉，茶道推演中发生异常：${e.message}</span>`;
    }

    isWaiting = false;
    updateBtnState();
    setTimeout(() => UI.input.focus(), 100);
    scrollToBottom();
}

// --- 渲染辅助方法 ---
function updateBtnState() {
    UI.sendBtn.disabled = isWaiting;
    if (isWaiting) {
        UI.sendBtn.innerHTML = '<i class="ph-bold ph-spinner-gap animate-spin text-xl"></i>';
    } else {
        UI.sendBtn.innerHTML = '<i class="ph-bold ph-paper-plane-right text-xl"></i>';
    }
}

function scrollToBottom() {
    setTimeout(() => {
        UI.scrollContainer.scrollTo({
            top: UI.scrollContainer.scrollHeight,
            behavior: 'smooth'
        });
    }, 50);
}

function appendUserMessage(text) {
    const wrapper = document.createElement('div');
    wrapper.className = 'message-row w-full flex justify-end mb-8';
    wrapper.innerHTML = `<div class="bubble-user max-w-[85%]">${escapeHTML(text)}</div>`;
    UI.chatView.appendChild(wrapper);
    scrollToBottom();
}

// 直接渲染 AI 消息（用于历史消息恢复，无需思考动画）
function addAIMessage(text) {
    const wrapper = document.createElement('div');
    wrapper.className = 'message-row w-full mb-8 flex gap-4 items-start';
    wrapper.innerHTML = `
        <div class="w-8 h-8 rounded-full bg-gradient-to-tr from-amber-500 to-orange-500 flex items-center justify-center shrink-0 mt-2">
            <i class="ph-fill ph-leaf text-white text-sm"></i>
        </div>
        <div class="flex-grow max-w-[calc(100%-3rem)]">
            <div class="bubble-ai md-content">${DOMPurify.sanitize(marked.parse(text))}</div>
        </div>
    `;
    UI.chatView.appendChild(wrapper);
    scrollToBottom();
}

function appendSystemMessage(text) {
    const wrapper = document.createElement('div');
    wrapper.className = 'message-row w-full flex justify-center mb-6';
    wrapper.innerHTML = `<div class="bg-white/5 border border-white/10 px-4 py-1.5 rounded-full text-xs text-[#86868b]">${escapeHTML(text)}</div>`;
    UI.chatView.appendChild(wrapper);
    scrollToBottom();
}

function createAIMessageContainer() {
    const wrapper = document.createElement('div');
    wrapper.className = 'message-row w-full mb-8 flex gap-4 items-start';
    wrapper.innerHTML = `
        <div class="w-8 h-8 rounded-full bg-gradient-to-tr from-amber-500 to-orange-500 flex items-center justify-center shrink-0 mt-2 shadow-lg shadow-orange-500/20">
            <i class="ph-fill ph-leaf text-white text-sm"></i>
        </div>
        <div class="flex-grow max-w-[calc(100%-3rem)]">
            <div class="thinking-panel flex flex-col items-start"></div>
            <div class="bubble-ai md-content hidden"></div>
        </div>
    `;
    UI.chatView.appendChild(wrapper);
    scrollToBottom();
    return wrapper;
}

function appendThinkStep(container, text, deactivatePrevious) {
    if (deactivatePrevious) {
        const prevStep = container.lastElementChild;
        if (prevStep) {
            prevStep.classList.remove('active');
            prevStep.querySelector('.blinking-dot').classList.add('hidden');
            prevStep.querySelector('.check-icon').classList.remove('hidden');
        }
    }
    const stepEl = document.createElement('div');
    stepEl.className = 'think-step active text-xs';
    stepEl.innerHTML = `
        <i class="ph-bold ph-check-circle text-[#ffcc00] hidden check-icon"></i>
        <div class="blinking-dot"></div>
        <span>${text}</span>
    `;
    container.appendChild(stepEl);
    scrollToBottom();
}

function finishThinking(container) {
    const lastStep = container.lastElementChild;
    if (lastStep) {
        lastStep.classList.remove('active');
        lastStep.querySelector('.blinking-dot').classList.add('hidden');
        lastStep.querySelector('.check-icon').classList.remove('hidden');
    }
    container.style.opacity = '0.4';
    container.style.marginBottom = '4px';
    container.style.padding = '8px 12px';
}

// 打字机效果：按段落逐段渲染，保证 Markdown 完整性
async function typeWriterRender(container, text) {
    container.classList.remove('hidden');
    // 按双换行（段落）分割，每个段落完整渲染，不会切断 markdown 语法
    const paragraphs = text.split('\n\n');
    let rendered = '';
    for (const para of paragraphs) {
        rendered += (rendered ? '\n\n' : '') + para;
        container.innerHTML = DOMPurify.sanitize(marked.parse(rendered));
        scrollToBottom();
        await new Promise(r => setTimeout(r, 80));
    }
}

function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, tag => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
    }[tag] || tag));
}

// 初始化（放在脚本末尾直接执行，避免 DOMContentLoaded 竞态）
try {
    handleNewChat();
    loadHistory();  // 从后端拉取历史会话列表
    console.log('茶语前端初始化完成');
} catch(e) {
    console.error('初始化失败:', e);
}

