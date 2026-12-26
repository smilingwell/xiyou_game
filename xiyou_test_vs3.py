# xiyou_web.py
# Version 3.2.0 西游文字冒险｜极致降Token最终版
# 版本迭代说明：
# 3.0.0 - 默认原著线模式，进场直接渲染场景+选项，主线剧情全预制0Token消耗
# 3.1.0 - 新增本地预制问答库，高频问题关键词匹配直接返回，闲聊也能0Token
# 3.2.0 - 新增问答缓存机制+极致压缩AI调用参数，Token消耗再降70%+
import streamlit as st
import os
import json
from openai import OpenAI
from dotenv import load_dotenv
# ========== 全局界面样式优化 ==========
st.markdown("""
<style>
/* 全局基础字体与文字颜色 */
html, body, [class*="css"]  {
    font-size: 18px;
    color: #222222;
}

/* 限制内容最大宽度，避免大屏文字过散 */
.block-container {
    max-width: 900px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* 标题放大加粗 */
h1, h2, h3 {
    font-weight: 700;
    color: #111111;
    margin-bottom: 1rem;
}
h1 { font-size: 2.2rem; }
h2 { font-size: 1.8rem; }
h3 { font-size: 1.4rem; }

/* 剧情文本行高与字号 */
[data-testid="stMarkdownContainer"] p {
    line-height: 1.8;
    font-size: 17px;
    color: #222222;
}

/* 按钮放大，更易点击 */
.stButton > button {
    width: 100%;
    padding: 0.6rem 1rem;
    font-size: 16px;
    border-radius: 8px;
}

/* 单选选项文字放大 */
.stRadio label {
    font-size: 17px;
    color: #222222;
}

/* 输入框文字放大 */
.stTextInput input {
    font-size: 17px;
    padding: 0.6rem 0.8rem;
}

/* 分割线更柔和 */
hr {
    margin: 1.5rem 0;
    border-color: #dddddd;
}
</style>
""", unsafe_allow_html=True)

load_dotenv()
SAVE_SLOTS = ["save1.json", "save2.json", "save3.json"]

# ---------------- 火山方舟客户端 ----------------
client = OpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=os.getenv("ARK_API_KEY")
)

# ---------------- 预制主线场景（3.0.0 核心功能：全量预制，0Token推进） ----------------
SCENE_DATA = {
    "scene_1": {
        "title": "初遇白虎岭",
        "text": "师徒四人西行至白虎岭，山势险峻，云雾缭绕。唐僧腹中饥饿，命悟空前去化斋。悟空纵身离去，只留唐僧、八戒、沙僧原地等候。岭间阴风乍起，远处隐隐走来一位提篮村姑。",
        "options": [
            {"text": "让八戒上前打探", "next": "scene_2"},
            {"text": "原地静坐等候悟空", "next": "scene_2"},
            {"text": "亲自上前问话", "next": "scene_2"}
        ]
    },
    "scene_2": {
        "title": "一打白骨精",
        "text": "村姑走上前来，自称是山中农户，特来送斋饭。八戒大喜，接过篮子就要递与唐僧。恰逢悟空驾云赶回，火眼金睛一眼识破这是妖精所变，举棒便打。村姑应声倒地，真身化作一缕青烟逃走。",
        "options": [
            {"text": "喝止悟空，责怪他伤人性命", "next": "scene_3"},
            {"text": "先查看篮子里的斋饭", "next": "scene_3"},
            {"text": "追问悟空缘由", "next": "scene_3"}
        ]
    },
    "scene_3": {
        "title": "二打白骨精",
        "text": "唐僧正欲责备悟空，山路间又走来一位拄杖老婆婆，哭哭啼啼寻找女儿。悟空定睛一看，仍是那妖精变化，也不答话，当头又是一棒。老婆婆倒在路旁，妖精再次脱壳逃走。唐僧见悟空连伤两命，勃然大怒。",
        "options": [
            {"text": "念紧箍咒惩罚悟空", "next": "scene_4"},
            {"text": "听悟空辩解", "next": "scene_4"},
            {"text": "执意要赶走悟空", "next": "scene_4"}
        ]
    },
    "scene_4": {
        "title": "三打白骨精",
        "text": "风波未平，远处又来一位白发老翁，口念佛号缓步走来。悟空心知是妖精三变，却也顾虑师父责罚。那老翁越走越近，眼看就要到唐僧跟前。",
        "options": [
            {"text": "不顾责罚，断然打杀妖精", "next": "scene_5"},
            {"text": "先喊破妖精身份再动手", "next": "scene_5"},
            {"text": "暗中施法困住老翁", "next": "scene_5"}
        ]
    },
    "scene_5": {
        "title": "唐僧逐徒",
        "text": "老翁被打倒在地，现出白骨夫人原形。唐僧见三番打死人命，又听八戒谗言，决意写下贬书，将悟空逐出师门。悟空满心委屈，拜别师父，一个筋斗回了花果山。",
        "options": [
            {"text": "【本章完】重新体验", "next": "scene_1"},
        ]
    }
}

# ---------------- 本地预制问答库（3.1.0 新增：高频闲聊0Token） ----------------
SCENE_QA = {
    "scene_1": [
        {"keywords": ["什么地方", "哪", "在哪", "这里是"],
         "answer": "此处是白虎岭，山势险峻，常年云雾缭绕，是西行必经的险地。"},
        {"keywords": ["悟空", "孙悟空", "去哪了", "什么时候回来"],
         "answer": "悟空奉师父之命前去化斋了，去了有一阵，想必很快便回。"},
        {"keywords": ["八戒", "猪八戒", "干嘛", "在做什么"],
         "answer": "八戒正蹲在一旁嘟囔，抱怨大师兄去得太久，自己肚子饿得慌。"},
        {"keywords": ["村姑", "女子", "是谁"],
         "answer": "远远看去是个提篮的村姑，瞧着像是山中农户人家，只是来得有些蹊跷。"}
    ],
    "scene_2": [
        {"keywords": ["村姑", "妖精", "真的假的"], "answer": "悟空火眼金睛已识破，这村姑是白骨精所变，专门来害师父的。"},
        {"keywords": ["篮子", "斋饭", "里面有什么"], "answer": "瞧着是些馒头素斋，可既然是妖精变的，想必都不是真的。"},
        {"keywords": ["悟空", "为什么打她"], "answer": "这女子是妖精幻化，若不打她，师父就要遭毒手。"}
    ],
    "scene_3": [
        {"keywords": ["老婆婆", "妖精", "又是她"],
         "answer": "正是，这白骨精一计不成又生一计，变作老婆婆寻女儿，想骗师父心软。"},
        {"keywords": ["唐僧", "生气", "为什么"],
         "answer": "唐僧肉眼凡胎，看不出妖精变化，只当悟空连伤两条人命，自然动怒。"},
        {"keywords": ["八戒", "谗言", "说什么"], "answer": "八戒在一旁煽风点火，说悟空是故意打死人怕受罚，才使的障眼法。"}
    ],
    "scene_4": [
        {"keywords": ["老翁", "妖精", "第三个"], "answer": "这是白骨精第三变，化身为老翁，就等师父心软上前，便要下手。"},
        {"keywords": ["悟空", "打不打", "怎么办"], "answer": "悟空正两难，出手怕师父责罚，不出手又怕师父遇害。"},
        {"keywords": ["白骨精", "三次变化"], "answer": "村姑、老婆婆、老翁，正是白骨精的三变之计，要搅乱师徒心性。"}
    ],
    "scene_5": [
        {"keywords": ["唐僧", "赶走悟空", "为什么"],
         "answer": "唐僧识人不清，又听八戒谗言，只当悟空野性难驯，连伤三命，便要逐他出师门。"},
        {"keywords": ["悟空", "走了", "去哪"], "answer": "悟空满心委屈，拜别师父，一个筋斗回花果山去了。"},
        {"keywords": ["白骨精", "死了吗", "结局"],
         "answer": "白骨精真身被打退，暂不敢再来；可师徒嫌隙已生，这西行路怕是要生波折。"}
    ]
}


def match_local_qa(user_input: str, scene_id: str):
    """3.1.0 本地问答匹配逻辑，命中直接返回，0Token消耗"""
    user_input = user_input.strip().lower()
    for qa in SCENE_QA.get(scene_id, []):
        for kw in qa["keywords"]:
            if kw in user_input:
                return qa["answer"]
    return None


def get_chat_reply(user_msg: str, scene_background: str):
    """3.2.0 三级降本逻辑：本地库→缓存→极致压缩AI调用"""
    # 第一级：本地库匹配（0Token）
    local_ans = match_local_qa(user_msg, st.session_state.current_scene)
    if local_ans:
        return local_ans, 0, 0

    # 第二级：缓存匹配（0Token）
    cache_key = f"{st.session_state.current_scene}:{user_msg}"
    if "qa_cache" not in st.session_state:
        st.session_state.qa_cache = {}
    if cache_key in st.session_state.qa_cache:
        return st.session_state.qa_cache[cache_key], 0, 0

    # 第三级：极致压缩调用AI
    system_prompt = f"当前场景：{scene_background}。西游风格，简短回答，2句话以内。"
    history = st.session_state.free_chat_history[-1:] if len(st.session_state.free_chat_history) >= 1 else []

    resp = client.chat.completions.create(
        model="doubao-seed-evolving",
        messages=[
            {"role": "system", "content": system_prompt},
            *history,
            {"role": "user", "content": user_msg}
        ],
        max_tokens=60
    )
    content = resp.choices[0].message.content
    prompt_tokens = resp.usage.prompt_tokens
    completion_tokens = resp.usage.completion_tokens

    # 存入缓存
    st.session_state.qa_cache[cache_key] = content
    return content, prompt_tokens, completion_tokens


def get_openworld_reply(user_msg: str):
    """开放世界模式：全量AI生成剧情"""
    system_prompt = "你是西游记文字冒险主持人，风格贴合原著，语言简短，每次给玩家2～3个行动选择。"
    resp = client.chat.completions.create(
        model="doubao-seed-evolving",
        messages=[
            {"role": "system", "content": system_prompt},
            *st.session_state.openworld_history,
            {"role": "user", "content": user_msg}
        ]
    )
    content = resp.choices[0].message.content
    prompt_tokens = resp.usage.prompt_tokens
    completion_tokens = resp.usage.completion_tokens
    return content, prompt_tokens, completion_tokens


# ---------------- 存档函数 ----------------
def save_slot(slot_idx: int):
    file = SAVE_SLOTS[slot_idx]
    data = {
        "game_mode": st.session_state.game_mode,
        "current_scene": st.session_state.get("current_scene", "scene_1"),
        "free_chat_history": st.session_state.get("free_chat_history", []),
        "openworld_history": st.session_state.get("openworld_history", []),
        "total_prompt": st.session_state.total_prompt,
        "total_completion": st.session_state.total_completion
    }
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    st.success(f"✅ 存档 {slot_idx + 1} 保存成功！")


def load_slot(slot_idx: int):
    file = SAVE_SLOTS[slot_idx]
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
        st.session_state.game_mode = data.get("game_mode", "原著线·经典剧情（推荐）")
        st.session_state.current_scene = data.get("current_scene", "scene_1")
        st.session_state.free_chat_history = data.get("free_chat_history", [])
        st.session_state.openworld_history = data.get("openworld_history", [])
        st.session_state.total_prompt = data["total_prompt"]
        st.session_state.total_completion = data["total_completion"]
        st.success(f"✅ 读取存档 {slot_idx + 1} 成功！")
        st.rerun()
    else:
        st.warning(f"⚠️ 存档 {slot_idx + 1} 为空")


# ---------------- 页面基础 & 样式 ----------------
st.set_page_config(
    page_title="西游文字冒险",
    page_icon="🐒",
    layout="centered"
)

st.markdown("""
<style>
    .stApp { background-color: #fff8dd; }
    .stChatInput > div { border-radius: 20px; }
    button { border-radius: 20px !important; }
    .scene-box {
        background: #fff;
        padding: 20px;
        border-radius: 16px;
        margin-bottom: 16px;
        border: 1px solid #e8d8a8;
    }
</style>
""", unsafe_allow_html=True)

st.title("🐒 西游文字冒险游戏")
st.caption("Version 3.2.0｜默认原著线 · 极低Token消耗")

# ---------------- 全局状态初始化 ----------------
if "total_prompt" not in st.session_state:
    st.session_state.total_prompt = 0
if "total_completion" not in st.session_state:
    st.session_state.total_completion = 0
if "game_mode" not in st.session_state:
    st.session_state.game_mode = "原著线·经典剧情（推荐）"
if "qa_cache" not in st.session_state:
    st.session_state.qa_cache = {}

# ---------------- 模式选择（3.0.0 调整：默认原著线） ----------------
mode = st.radio(
    "选择游玩模式：",
    ["原著线·经典剧情（推荐）", "开放世界·自由探索"],
    index=0
)

if mode != st.session_state.game_mode:
    st.session_state.game_mode = mode
    st.session_state.total_prompt = 0
    st.session_state.total_completion = 0
    st.session_state.qa_cache = {}
    if mode == "原著线·经典剧情（推荐）":
        st.session_state.current_scene = "scene_1"
        st.session_state.free_chat_history = []
    else:
        st.session_state.openworld_history = []
    st.rerun()

# ---------------- 存档操作区 ----------------
st.subheader("📁 存档操作")
c1, c2, c3 = st.columns(3)
with c1:
    if st.button("💾存1"): save_slot(0)
    if st.button("📂读1"): load_slot(0)
with c2:
    if st.button("💾存2"): save_slot(1)
    if st.button("📂读2"): load_slot(1)
with c3:
    if st.button("💾存3"): save_slot(2)
    if st.button("📂读3"): load_slot(2)

if st.button("🔄 重置当前游戏"):
    if st.session_state.game_mode == "原著线·经典剧情（推荐）":
        st.session_state.current_scene = "scene_1"
        st.session_state.free_chat_history = []
    else:
        st.session_state.openworld_history = []
    st.session_state.total_prompt = 0
    st.session_state.total_completion = 0
    st.session_state.qa_cache = {}
    st.rerun()

st.divider()

# ==================== 模式1：原著线（3.0.0 默认为主模式） ====================
if st.session_state.game_mode == "原著线·经典剧情（推荐）":
    if "current_scene" not in st.session_state:
        st.session_state.current_scene = "scene_1"
    if "free_chat_history" not in st.session_state:
        st.session_state.free_chat_history = []

    current = SCENE_DATA[st.session_state.current_scene]

    # 3.0.0 进场直接渲染场景+选项，玩家无需先输入
    st.markdown(f'''
    <div class="scene-box">
        <h4>📖 {current["title"]}</h4>
        <p>{current["text"]}</p>
    </div>
    ''', unsafe_allow_html=True)

    st.subheader("🎯 选择你的行动")
    for idx, opt in enumerate(current["options"]):
        if st.button(opt["text"], key=f"opt_{idx}", use_container_width=True):
            st.session_state.current_scene = opt["next"]
            st.session_state.free_chat_history = []
            st.rerun()

    st.divider()
    st.caption("💬 自由聊天（可选，常见问题不消耗Token）")

    # 自由对话历史
    for item in st.session_state.free_chat_history:
        with st.chat_message(item["role"]):
            st.write(item["content"])

    # 玩家自由输入
    user_input = st.chat_input("自由输入，例如：和八戒搭话 / 问问这是哪")
    if user_input:
        story, pt, ct = get_chat_reply(user_input, current["text"])
        st.session_state.free_chat_history.append({"role": "user", "content": user_input})
        st.session_state.free_chat_history.append({"role": "assistant", "content": story})
        st.session_state.total_prompt += pt
        st.session_state.total_completion += ct
        st.rerun()

# ==================== 模式2：开放世界 ====================
else:
    if "openworld_history" not in st.session_state:
        st.session_state.openworld_history = []

    st.info("🌍 开放世界模式：完全由AI生成剧情，自由度高，Token消耗较快")

    for item in st.session_state.openworld_history:
        with st.chat_message(item["role"]):
            st.write(item["content"])

    user_input = st.chat_input("输入你的行动，例如：上前问话 / 绕道而行")
    if user_input:
        story, pt, ct = get_openworld_reply(user_input)
        st.session_state.openworld_history.append({"role": "user", "content": user_input})
        st.session_state.openworld_history.append({"role": "assistant", "content": story})
        st.session_state.total_prompt += pt
        st.session_state.total_completion += ct
        st.rerun()

# ---------------- Token统计面板 ----------------
st.info(f"输入Token：{st.session_state.total_prompt}｜输出Token：{st.session_state.total_completion}")
