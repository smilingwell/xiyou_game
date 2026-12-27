# xiyou_web.py
# Version 4.0.0 西游·猴王出世｜时辰制 · 区域探索 · 品质锻造
# 新增：历练战斗、炼宝锻造、行囊管理、人物修炼跳天、图鉴系统

import streamlit as st
import os
import json
from openai import OpenAI
from dotenv import load_dotenv
import random

# ========== 导入核心模块（带自诊断，适配 Streamlit Cloud） ==========
# 1) 把自己的所在目录加进模块搜索路径：解决“文件明明在同目录却 ModuleNotFoundError”
import sys as _sys
_HERE = os.getcwd()
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    pass
if _HERE not in _sys.path:
    _sys.path.insert(0, _HERE)

# 2) 导入失败时不再被 Streamlit 的脱敏红框吞掉，直接把真实原因显示在页面上
try:
    from xiyou_story_system import (
        REALMS, MAPS, NODES, PEACHES, MATERIALS, MATERIAL_INFO,
        EQUIP_RECIPES, ENEMIES, AREAS, AREAS_BY_MAP,
        QUALITY_TABLE, QUALITY_ORDER, FORGE_TIERS, QI_PER_SHICHEN,
        SHICHEN_PER_DAY, roll_quality, MAP_UNLOCK_STORY, map_story_ready, LOCKED_MAPS,
        karma_tier, KARMA_MIN, KARMA_MAX, classify_choice,
    )
    from start_ui import render_start_screen, render_save_panel, auto_save
except Exception as _import_err:
    st.error("模块导入失败：" + type(_import_err).__name__ + "：" + str(_import_err))
    st.write("当前运行目录：" + _HERE)
    try:
        st.write("该目录下的文件：" + "、".join(sorted(os.listdir(_HERE))))
    except Exception:
        st.write("目录读取失败，请到 Manage app -> Logs 查看完整日志。")
    st.info("排查提示：若上面文件列表里没有 xiyou_story_system.py 或 start_ui.py，"
            "说明这两个文件没提交到 GitHub；若文件在但仍报 cannot import name，"
            "说明服务器上是旧版文件，需重新推送最新的 xiyou_story_system.py。")
    st.stop()

# ========== 全局样式 ==========
st.markdown("""
<style>
/* ===== 黑底白字主题（2026-12-27） ===== */
:root {
    --background-color: #000000;
    --secondary-background-color: #141414;
    --text-color: #ffffff;
}
html, body, [class*="css"] {
    font-size: 17px;
    color: #f5f5f5 !important;
}
.stApp {
    background-color: #000000 !important;
    color: #ffffff !important;
}
.block-container {
    max-width: 900px;
    padding-top: 1rem;
    padding-bottom: 4rem;
}
h1, h2, h3 {
    font-weight: 700;
    color: #ffffff !important;
    margin-bottom: 0.8rem;
}
h2 { font-size: 1.5rem; }
h3 { font-size: 1.2rem; }

/* 正文、说明、引用、表格统一白字 */
.stMarkdown, .stCaption, .stText, .stAlert, .stJson,
[data-testid="stMarkdownContainer"],
[data-testid="stCaptionContainer"] {
    color: #f5f5f5 !important;
}
.stMarkdown a, .stMarkdown a:visited {
    color: #8fc7ff !important;
}
.stAlert {
    background-color: #161616 !important;
    border: 1px solid #3a3a3a !important;
}
.stAlert * {
    color: #f5f5f5 !important;
}

/* 卡片 / 边框容器 */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"] {
    background-color: #121212 !important;
    border: 1px solid #333333 !important;
    border-radius: 12px !important;
}
[data-testid="stExpander"] details summary,
[data-testid="stExpander"] summary {
    color: #ffffff !important;
}

/* 按钮：默认深色，主按钮保持醒目的红绿国风色 */
.stButton > button {
    width: 100%;
    padding: 0.5rem 0.8rem;
    font-size: 15px;
    border-radius: 8px;
    background-color: #1f1f1f !important;
    color: #ffffff !important;
    border: 1px solid #4a4a4a !important;
}
.stButton > button:hover {
    background-color: #2c2c2c !important;
    border-color: #8a6d3b !important;
    color: #ffffff !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(180deg, #2e6e58 0%, #1e4d3f 100%) !important;
    border: 1px solid #c8a45d !important;
    color: #fff8df !important;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(180deg, #388167 0%, #245c4b 100%) !important;
    color: #ffffff !important;
}
.stButton > button:disabled {
    background-color: #171717 !important;
    color: #777777 !important;
    border-color: #2c2c2c !important;
}

/* 输入框 / 下拉框 / 数字框 */
.stTextInput input, .stTextArea textarea,
.stNumberInput input, .stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div,
.stChatInput > div {
    background-color: #161616 !important;
    color: #ffffff !important;
    border-color: #4a4a4a !important;
}
.stChatInput textarea, .stChatInput input {
    color: #ffffff !important;
}
.stChatInput button {
    background-color: #2e6e58 !important;
    color: #ffffff !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {
    color: #888888 !important;
}
[data-baseweb="select"] [data-baseweb="menu"],
[data-baseweb="popover"] {
    background-color: #1a1a1a !important;
    color: #ffffff !important;
}
[data-baseweb="select"] [role="option"] {
    color: #ffffff !important;
    background-color: #1a1a1a !important;
}
[data-baseweb="select"] [role="option"]:hover,
[data-baseweb="select"] [role="option"][aria-selected="true"] {
    background-color: #2e4a40 !important;
}

/* 标签页 */
.stTabs [data-baseweb="tab-list"] {
    gap: 2px;
}
.stTabs [data-baseweb="tab"] {
    height: 3rem;
    border-radius: 8px 8px 0 0;
    color: #bbbbbb !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: #ffffff !important;
}
.stTabs [data-baseweb="tab-highlight"] {
    background-color: #c8a45d !important;
}

hr {
    margin: 1rem 0;
    border-color: #333333 !important;
}
.battle-log {
    background: #141414 !important;
    color: #eeeeee !important;
    border: 1px solid #333333;
    padding: 0.8rem;
    border-radius: 8px;
    height: 200px;
    overflow-y: auto;
    font-size: 14px;
    line-height: 1.6;
}

/* 数据表 / 指标卡 */
.stDataFrame, .stTable {
    background-color: #121212 !important;
}
.stDataFrame table, .stTable table {
    color: #f0f0f0 !important;
}
[data-testid="stMetric"], [data-testid="stMetricValue"],
[data-testid="stMetricLabel"] {
    color: #ffffff !important;
}
.stMetric label {
    color: #bbbbbb !important;
}

/* 侧边栏 */
[data-testid="stSidebar"] {
    background-color: #0d0d0d !important;
    border-right: 1px solid #2a2a2a;
}
[data-testid="stSidebar"] * {
    color: #f0f0f0 !important;
}
</style>
""", unsafe_allow_html=True)

load_dotenv()

# ---------------- 火山方舟客户端 ----------------
client = OpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=os.getenv("ARK_API_KEY")
)

# ---------------- 三打白骨精支线剧情 ----------------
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

# ---------------- 本地问答库 ----------------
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
        {"keywords": ["八戒", "谗言", "说什么"],
         "answer": "八戒在一旁煽风点火，说悟空是故意打死人怕受罚，才使的障眼法。"}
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
    user_input = user_input.strip().lower()
    for qa in SCENE_QA.get(scene_id, []):
        for kw in qa["keywords"]:
            if kw in user_input:
                return qa["answer"]
    return None


def get_chat_reply(user_msg: str, scene_background: str):
    local_ans = match_local_qa(user_msg, st.session_state.current_scene)
    if local_ans:
        return local_ans, 0, 0

    cache_key = f"{st.session_state.current_scene}:{user_msg}"
    if "qa_cache" not in st.session_state:
        st.session_state.qa_cache = {}
    if cache_key in st.session_state.qa_cache:
        return st.session_state.qa_cache[cache_key], 0, 0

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

    st.session_state.qa_cache[cache_key] = content
    return content, prompt_tokens, completion_tokens


def get_openworld_reply(user_msg: str):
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


# ==========================================================
# 西游顾问：只回答游戏内事件 / 装备获取 / 下一步建议
# ==========================================================
ADVISOR_SYSTEM_PROMPT = """你是《西游·猴王出世》养成游戏内置的「西游顾问」。
【你的职责】
只回答与本游戏有关的问题，包括：当前剧情与选项、境界突破、地图解锁、
材料获取、敌人掉落、装备锻造、蟠桃效果、战斗与修炼机制、下一步该做什么。

【回答规则】
1. 严格依据用户提供的【当前游戏数据】和游戏设定作答，不得编造不存在的
   装备、材料、敌人、剧情节点、数值或掉落。数据里没有的内容，直接说
   "游戏中暂无相关信息，建议你先在据点/历练页查看"，不要猜测。
2. 当玩家问"我想获得某装备/某材料，接下来该做什么"时，要给出可执行步骤：
   - 需要哪些材料、各需要多少；
   - 每种材料在哪张地图的哪个区域、打哪个敌人掉落（数据中有掉落区间就写区间）；
   - 是否要先习得对应等级的锻造术（用签到值学）、境界和地图是否够；
   - 区域探索进度是否到 100%（到了才能挑战首领，打赢才能一键扫荡）；
   - 材料够了之后到「炼宝」页炼制，每次随机凡品/良品/珍品；
   - 如果是突破/主线卡住，说明先打坐攒灵气、或去哪个地图走哪段剧情。
3. 玩家问与游戏无关的话题（闲聊、写代码、现实常识、其他游戏等），
   礼貌拒绝并把话题引回游戏，例如："这个问题不在我能解答的范围内，
   我只熟悉本游戏的剧情和养成玩法。"
4. 回答简短、条理清楚，优先用分点，一般不超过 150 字；不要剧透
   尚未解锁的剧情和装备。
5. 不要替玩家做决定、不要声称已经帮玩家获得物品或推进剧情，你只提供建议。"""


def build_advisor_context():
    """把玩家当前的真实游戏状态拼成给 AI 的事实上下文。"""
    s = st.session_state
    lines = []

    # 境界 / 灵气 / 善恶 / 天数
    ri = int(s.get("realm_idx", 0))
    realm = REALMS[min(ri, len(REALMS) - 1)]
    lines.append(
        f"当前境界：{realm['name']}（气血{realm['hp']} 攻击{realm['atk']} "
        f"防御{realm['def']}，突破需灵气{realm['need_qi']}，"
        f"打坐每时辰产灵气{realm.get('qi_per_shichen')}）；"
        f"当前灵气：{int(s.get('qi', 0))}；"
        f"善恶值：{s.get('morality', 0)}；"
        f"游戏时间：第{s.get('game_day', 1)}天，累计{s.get('shichen', 0)}时辰。"
    )

    lines.append(
        f"时间规则：1天=12时辰；剧情每个选项花1时辰且不给灵气；"
        f"探索一次1时辰（进度+10~15%）、挑战首领2时辰、扫荡5时辰；"
        f"灵气只来自打坐与战斗。"
    )

    # 地图与解锁
    unlocked = s.get("unlocked_maps", set())
    cur_id = s.get("current_map", "huaguoshan")
    cur = MAPS.get(cur_id, {})
    lines.append(
        f"当前所在地图：{cur.get('name', cur_id)}"
        f"（{cur.get('desc', '')}）；"
        f"已解锁：{'、'.join(MAPS[m]['name'] for m in unlocked if m in MAPS) or '无'}。"
    )
    map_info = []
    for mid, m in MAPS.items():
        map_info.append(
            f"{m['name']}（需{REALMS[m['realm_idx']]['name']}，"
            f"入口剧情{m.get('entry_node')}）"
        )
    lines.append("全部地图及解锁境界：" + "；".join(map_info) + "。")

    # 当前剧情节点与选项
    nid = s.get("current_story_node")
    if nid in NODES:
        node = NODES[nid]
        opts = "；".join(
            f"{c.get('key')}.{c.get('text')}" for c in node.get("choices", [])
        )
        lines.append(f"当前剧情：{node.get('title')}，可选：{opts}。")
    if s.get("story_page") == "story":
        lines.append("玩家正处于剧情选择页。")

    # 材料 / 蟠桃 / 装备
    mats = s.get("materials", {})
    have = [f"{k}×{v}" for k, v in mats.items() if v]
    lines.append("持有材料：" + ("、".join(have) if have else "无"))
    peaches = s.get("peaches", {})
    phave = [f"{k}×{v}" for k, v in peaches.items() if v]
    lines.append("持有蟠桃：" + ("、".join(phave) if phave else "无"))
    equip = s.get("equip", {})
    eq_have = [
        f"{slot}=【{it.get('quality')}】{it.get('name')}（攻+{it.get('atk')} 防+{it.get('def')}）"
        for slot, it in equip.items() if it
    ]
    lines.append("已装备：" + ("、".join(eq_have) if eq_have else "无"))
    lines.append(
        "锻造：当前锻造术等级 %s，签到值 %s；品质概率 凡品89%%/良品10%%/珍品1%%。"
        % (s.get("forge_level", 0), s.get("sign_points", 0))
    )

    # 探索进度
    prog = s.get("area_progress", {})
    cleared = s.get("area_boss_cleared", set())
    area_lines = []
    for aid, a in AREAS.items():
        p = int(prog.get(aid, 0))
        mark = "已清剿" if aid in cleared else ("首领可战" if p >= 100 else f"探索{p}%")
        area_lines.append(
            f"{a['name']}（{MAPS[a['map']]['name']}，需{REALMS[a['realm']]['name']}，"
            f"{mark}，小怪：{'、'.join(a['mobs'])}，首领：{a['boss']}）"
        )
    lines.append("各区域状态：" + "；".join(area_lines) + "。")

    # 装备配方 + 材料产地
    recipe_lines = []
    for name, r in EQUIP_RECIPES.items():
        parts = []
        for mat, num in r.get("materials", {}).items():
            src = MATERIAL_INFO.get(mat, {}).get("from", [])
            parts.append(
                f"{mat}×{num}（产地：{'、'.join(src) if src else '未知'}）"
            )
        recipe_lines.append(
            f"- {name}【{r.get('type')}】攻击+{r.get('atk')} "
            f"防御+{r.get('def')}，需要：{'，'.join(parts)}"
        )
    lines.append("全部装备配方：\n" + "\n".join(recipe_lines))

    # 敌人与掉落
    enemy_lines = []
    for mid, m in MAPS.items():
        drops = []
        for en in m.get("enemies", []):
            e = ENEMIES.get(en, {})
            ds = "、".join(
                f"{k}×{v[0]}-{v[1]}" if isinstance(v, tuple) else f"{k}×{v}"
                for k, v in e.get("drop", {}).items()
            )
            drops.append(
                f"{en}（气血{e.get('hp')} 攻击{e.get('atk')} "
                f"防御{e.get('def')}，掉落：{ds or '无'}）"
            )
        enemy_lines.append(f"- {m['name']}：{'；'.join(drops)}")
    lines.append("各地图敌人与掉落：\n" + "\n".join(enemy_lines))

    # 三打白骨精支线的当前场景
    if s.get("game_mode") == "三打白骨精·经典支线":
        scene = SCENE_DATA.get(s.get("current_scene"), {})
        if scene:
            lines.append(
                f"当前支线「三打白骨精」：{scene.get('title')}，"
                f"剧情：{scene.get('text')}"
            )

    return "\n".join(lines)


def ask_advisor(user_text: str):
    """调用 AI 顾问，返回 (回答, 输入token, 输出token)。"""
    history = st.session_state.setdefault("ai_chat_history", [])
    messages = [
        {"role": "system",
         "content": ADVISOR_SYSTEM_PROMPT + "\n\n【当前游戏数据】\n"
         + build_advisor_context()}
    ]
    # 只带最近 8 轮，避免上下文过长
    messages.extend(history[-8:])
    messages.append({"role": "user", "content": user_text})

    resp = client.chat.completions.create(
        model=os.getenv("ADVISOR_MODEL") or "doubao-seed-evolving",
        messages=messages,
        max_tokens=500,
        temperature=0.3,
    )
    content = resp.choices[0].message.content
    pt = resp.usage.prompt_tokens
    ct = resp.usage.completion_tokens
    return content, pt, ct


def render_advisor_sidebar():
    """常驻侧边栏：可收起/展开，历史记录保存在 session_state。"""
    if "ai_panel_open" not in st.session_state:
        st.session_state.ai_panel_open = False
    if "ai_chat_history" not in st.session_state:
        st.session_state.ai_chat_history = []

    with st.sidebar:
        st.markdown("### 🤖 西游顾问")
        st.caption("只回答剧情、装备材料、下一步怎么玩")

        if st.button(
            "收起对话" if st.session_state.ai_panel_open else "打开顾问",
            key="ai_toggle_btn",
            use_container_width=True,
        ):
            st.session_state.ai_panel_open = not st.session_state.ai_panel_open
            st.rerun()

        if not st.session_state.ai_panel_open:
            st.info("顾问已收起。点上面的按钮展开，对话记录会保留。")
            if st.session_state.ai_chat_history:
                st.caption(
                    f"已有 {len(st.session_state.ai_chat_history)} 条对话记录"
                )
            return

        history = st.session_state.ai_chat_history
        for msg in history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        with st.form("ai_advisor_form", clear_on_submit=True):
            q = st.text_input(
                "问顾问：例如「我想获得兽骨短棍，接下来该做什么？」",
                key="ai_advisor_input",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("发送", use_container_width=True)

        if submitted and q.strip():
            history.append({"role": "user", "content": q.strip()})
            with st.spinner("顾问正在查游戏数据…"):
                try:
                    ans, pt, ct = ask_advisor(q.strip())
                except Exception as exc:
                    ans = (
                        "顾问暂时连不上模型，稍后再试。"
                        f"（{type(exc).__name__}: {exc}）"
                    )
                    pt = ct = 0
            history.append({"role": "assistant", "content": ans})
            st.session_state.total_prompt += pt
            st.session_state.total_completion += ct
            st.rerun()

        if st.button("清空对话记录", key="ai_clear_btn"):
            st.session_state.ai_chat_history = []
            st.rerun()


# ---------------- 页面配置 ----------------
st.set_page_config(
    page_title="西游·猴王出世",
    page_icon="🐒",
    layout="centered"
)

st.markdown("""
<style>
    .stApp { background-color: #000000 !important; }
    .stChatInput > div { border-radius: 20px; }
    button { border-radius: 12px !important; }
    .scene-box {
        background: #141414 !important;
        color: #f5f5f5 !important;
        padding: 20px;
        border-radius: 16px;
        margin-bottom: 16px;
        border: 1px solid #3a3a3a;
    }
</style>
""", unsafe_allow_html=True)

st.title("🐒 西游·猴王出世")
st.caption("从仙石迸裂到大闹天宫 | 养成·修炼·战斗·锻造")

# ========== 全局状态初始化 ==========
if "total_prompt" not in st.session_state:
    st.session_state.total_prompt = 0
if "total_completion" not in st.session_state:
    st.session_state.total_completion = 0
if "game_mode" not in st.session_state:
    st.session_state.game_mode = "猴王出世·养成剧情（主线）"
if "qa_cache" not in st.session_state:
    st.session_state.qa_cache = {}

# 养成核心字段
if "realm_idx" not in st.session_state:
    st.session_state.realm_idx = 0
if "qi" not in st.session_state:
    st.session_state.qi = 0
if "morality" not in st.session_state:
    st.session_state.morality = 0
if "shichen" not in st.session_state:
    st.session_state.shichen = 0          # 总时辰，1 天 = 12 时辰
if "game_day" not in st.session_state:
    st.session_state.game_day = 1
if "today_signed" not in st.session_state:
    st.session_state.today_signed = False
if "current_map" not in st.session_state:
    st.session_state.current_map = "huaguoshan"
if "current_story_node" not in st.session_state:
    st.session_state.current_story_node = "hgs_chushi"
if "unlocked_maps" not in st.session_state:
    st.session_state.unlocked_maps = {"huaguoshan"}
if "materials" not in st.session_state:
    st.session_state.materials = {k: 0 for k in MATERIALS}
if "peaches" not in st.session_state:
    st.session_state.peaches = {k: 0 for k in PEACHES}
if "sign_points" not in st.session_state:
    st.session_state.sign_points = 0
if "equip" not in st.session_state:
    st.session_state.equip = {"武器": None, "护甲": None, "饰品": None}
if "equip_bag" not in st.session_state:
    st.session_state.equip_bag = []        # 已炼成的装备（可重复，按品质不同）
if "forge_level" not in st.session_state:
    st.session_state.forge_level = 0       # 0 = 还没学锻造术
if "craft_pity" not in st.session_state:
    st.session_state.craft_pity = {"good": 0, "epic": 0}
if "area_progress" not in st.session_state:
    st.session_state.area_progress = {}    # area_id -> 探索进度 0~100
if "area_boss_cleared" not in st.session_state:
    st.session_state.area_boss_cleared = []  # 已通过首领的区域，解锁扫荡
if "done_nodes" not in st.session_state:
    st.session_state.done_nodes = []       # 已经做过选择的剧情节点
if "story_page" not in st.session_state:
    st.session_state.story_page = "map"
if "main_tab" not in st.session_state:
    st.session_state.main_tab = 0

# ========== 读档后补齐新字段（旧存档里可能缺新材料/新蟠桃） ==========
for _mat in MATERIALS:
    if _mat not in st.session_state.materials:
        st.session_state.materials[_mat] = 0
for _peach in PEACHES:
    if _peach not in st.session_state.peaches:
        st.session_state.peaches[_peach] = 0
for _slot in ("武器", "护甲", "饰品"):
    if _slot not in st.session_state.equip:
        st.session_state.equip[_slot] = None
    # 旧存档里装备存的是名字字符串，这里转成带品质的字典
    _old = st.session_state.equip[_slot]
    if isinstance(_old, str):
        _r = EQUIP_RECIPES.get(_old)
        st.session_state.equip[_slot] = {
            "name": _old,
            "quality": "凡品",
            "slot": _slot,
            "atk": _r["atk"] if _r else 0,
            "def": _r["def"] if _r else 0,
        }
if isinstance(st.session_state.get("unlocked_maps"), list):
    st.session_state.unlocked_maps = set(st.session_state.unlocked_maps)
if isinstance(st.session_state.get("area_boss_cleared"), list):
    st.session_state.area_boss_cleared = set(st.session_state.area_boss_cleared)
if isinstance(st.session_state.get("done_nodes"), list):
    st.session_state.done_nodes = set(st.session_state.done_nodes)
st.session_state.realm_idx = min(int(st.session_state.realm_idx), len(REALMS) - 1)
st.session_state.game_day = int(st.session_state.shichen) // SHICHEN_PER_DAY + 1

# 战斗状态
if "battle_state" not in st.session_state:
    st.session_state.battle_state = "idle"  # idle / fighting / end
if "current_enemy_name" not in st.session_state:
    st.session_state.current_enemy_name = ""
if "enemy_hp" not in st.session_state:
    st.session_state.enemy_hp = 0
if "player_hp" not in st.session_state:
    st.session_state.player_hp = 0
if "battle_kind" not in st.session_state:
    st.session_state.battle_kind = "mob"    # mob / boss / sweep
if "battle_area" not in st.session_state:
    st.session_state.battle_area = None
if "battle_log" not in st.session_state:
    st.session_state.battle_log = []


# ========== 时间 / 属性小工具 ==========
def tick_time(n=1):
    """推进时辰。1 天 = 12 时辰。"""
    st.session_state.shichen = int(st.session_state.get("shichen", 0)) + n
    st.session_state.game_day = st.session_state.shichen // SHICHEN_PER_DAY + 1


def qi_per_shichen():
    ri = min(int(st.session_state.realm_idx), len(QI_PER_SHICHEN) - 1)
    rate = QI_PER_SHICHEN[ri]
    buff = st.session_state.get("peach_buff")
    if buff:
        rate *= buff.get("rate", 1)
    return rate


def player_stats():
    """玩家当前攻防血（含装备品质加成 + 善恶修正）。"""
    realm = REALMS[st.session_state.realm_idx]
    eq_atk = sum((it or {}).get("atk", 0) for it in st.session_state.equip.values())
    eq_def = sum((it or {}).get("def", 0) for it in st.session_state.equip.values())
    mor = st.session_state.morality
    if mor <= -60:
        atk_mod, def_mod = 0.10, -0.08
    elif mor <= -20:
        atk_mod, def_mod = 0.06, -0.04
    elif mor <= 19:
        atk_mod, def_mod = 0.0, 0.0
    elif mor <= 59:
        atk_mod, def_mod = 0.0, 0.05
    else:
        atk_mod, def_mod = -0.06, 0.10
    return {
        "hp": realm["hp"],
        "atk": max(1, int((realm["atk"] + eq_atk) * (1 + atk_mod))),
        "def": max(0, int((realm["def"] + eq_def) * (1 + def_mod))),
        "eq_atk": eq_atk,
        "eq_def": eq_def,
    }


def next_pending_node(map_id):
    """这张图上第一段还没走过的剧情。"""
    for nid, node in NODES.items():
        if node.get("map") == map_id and nid not in st.session_state.done_nodes:
            return nid
    return MAPS[map_id]["entry_node"]


def add_materials(drops):
    got = []
    for mat, num in drops.items():
        if num > 0:
            st.session_state.materials[mat] = st.session_state.materials.get(mat, 0) + num
            got.append(f"{mat}×{num}")
    return got


def roll_drops(enemy):
    drops = {}
    for mat, rng in enemy.get("drop", {}).items():
        n = random.randint(rng[0], rng[1]) if isinstance(rng, (tuple, list)) else int(rng)
        if n > 0:
            drops[mat] = drops.get(mat, 0) + n
    return drops

# ========== 开始界面拦截 ==========
# 读档时 player_name 因输入框已创建而被暂存；在任何控件创建前消费掉。
if "_pending_player_name" in st.session_state:
    st.session_state["player_name"] = st.session_state.pop("_pending_player_name")

if not st.session_state.get("started"):
    render_start_screen()
    st.stop()

# ========== 常驻 AI 顾问侧边栏（切地图/标签/模式都不关闭） ==========
render_advisor_sidebar()

# ---------------- 模式选择 ----------------
mode = st.radio(
    "选择游玩模式：",
    ["猴王出世·养成剧情（主线）", "三打白骨精·经典支线", "开放世界·自由探索"],
    index=0
)

if mode != st.session_state.game_mode:
    st.session_state.game_mode = mode
    st.session_state.total_prompt = 0
    st.session_state.total_completion = 0
    st.session_state.qa_cache = {}
    if mode == "猴王出世·养成剧情（主线）":
        st.session_state.story_page = "map"
        st.session_state.current_story_node = "hgs_chushi"
    elif mode == "三打白骨精·经典支线":
        st.session_state.current_scene = "scene_1"
        st.session_state.free_chat_history = []
    else:
        st.session_state.openworld_history = []
    st.rerun()

# ---------------- 存档管理 ----------------
with st.expander("📁 存档管理", expanded=False):
    if st.button("📂 打开存档面板"):
        st.session_state["show_save_panel"] = True
        st.rerun()
    if st.session_state.get("show_save_panel"):
        render_save_panel()

st.divider()

# ==================== 主线：猴王出世·完整养成系统 ====================
def apply_story_choice(choice):
    """结算一次剧情选择：善恶值 + 物品 + 回执 + 推进节点。
    按钮点击和 AI 自由输入都走这里，保证结果一致。
    剧情不产灵气，只花 1 个时辰。"""
    # 0) 耗时：一个选择 = 一个时辰
    tick_time(1)

    # 1) 善恶值（限制在 -100 ~ 100）
    st.session_state.morality = max(
        -100, min(100, st.session_state.morality + choice["morality"])
    )

    # 2) 发奖：只发材料 / 蟠桃，灵气一律不给（灵气只能靠打坐和战斗）
    reward = choice.get("reward") or {}
    got = []
    for mat, num in reward.get("materials", {}).items():
        st.session_state.materials[mat] = \
            st.session_state.materials.get(mat, 0) + num
        got.append(f"{mat}×{num}")
    for peach, num in reward.get("peaches", {}).items():
        st.session_state.peaches[peach] = \
            st.session_state.peaches.get(peach, 0) + num
        got.append(f"{peach}×{num}")

    # 3) 回执文本
    tier_name, _ = karma_tier(st.session_state.morality)
    st.session_state.story_say = (
        f"{choice.get('say', '')}\n\n"
        f"善恶值 {choice['morality']:+d} → {st.session_state.morality}（{tier_name}）"
        f"　·　耗时 1 时辰"
    )
    st.session_state.story_got = got
    if choice.get("battle"):
        st.session_state.story_say += "\n\n⚔ 此战可在「历练」对应的区域完成。"

    # 4) 记录已走完的节点，推进到下一节点
    st.session_state.done_nodes.add(st.session_state.current_story_node)
    nxt = choice["next"]
    st.session_state.current_story_node = nxt
    if nxt is None:
        st.session_state.story_page = "map"
    else:
        nxt_map = NODES.get(nxt, {}).get("map")
        if nxt_map and nxt_map != st.session_state.current_map:
            # 下一段在别处，先回据点换地图，不自动瞬移
            st.session_state.story_page = "map"
            st.session_state.story_say += (
                f"\n\n下一段在【{MAPS[nxt_map]['name']}】，"
                f"回据点选那张地图再进去。"
            )

    # 5) 解锁地图：境界够 + 前一段剧情走完
    for mid, m in MAPS.items():
        if (st.session_state.realm_idx >= m["realm_idx"]
                and map_story_ready(st.session_state.done_nodes, mid)):
            st.session_state.unlocked_maps.add(mid)




def start_battle(enemy_name, kind="mob", area=None):
    """进入战斗：记录敌人、玩家当前气血、战斗类型。"""
    e = ENEMIES[enemy_name]
    st.session_state.current_enemy_name = enemy_name
    st.session_state.enemy_hp = e["hp"]
    st.session_state.player_hp = player_stats()["hp"]
    st.session_state.battle_kind = kind
    st.session_state.battle_area = area
    st.session_state.battle_log = [f"遭遇了 {enemy_name}！"]
    st.session_state.battle_state = "fighting"


def finish_battle(win):
    """结算战斗：掉落、灵气、首领首通解锁扫荡。"""
    ename = st.session_state.current_enemy_name
    e = ENEMIES[ename]
    if win:
        drops = roll_drops(e)
        got = add_materials(drops)
        qi_gain = int(e.get("qi", 0))
        if qi_gain:
            st.session_state.qi += qi_gain
        st.session_state.battle_log.append(f"{ename} 被打倒了！")
        if got:
            st.session_state.battle_log.append("获得：" + "、".join(got))
        if qi_gain:
            st.session_state.battle_log.append(f"灵气 +{qi_gain}")
        aid = st.session_state.battle_area
        if st.session_state.battle_kind == "boss" and aid:
            if aid not in st.session_state.area_boss_cleared:
                st.session_state.area_boss_cleared.add(aid)
                st.session_state.sign_points += 10
                st.session_state.battle_log.append(
                    f"「{AREAS[aid]['name']}」已清剿，解锁一键扫荡；签到值 +10。"
                )
    else:
        st.session_state.battle_log.append("你被打倒在地。")
        st.session_state.battle_log.append("回了据点调息，气血已复原。")
    st.session_state.battle_state = "end"

if st.session_state.game_mode == "猴王出世·养成剧情（主线）":

    # ---------- 剧情页 ----------
    if st.session_state.story_page == "story":
        node_id = st.session_state.current_story_node
        if not node_id or node_id not in NODES:
            st.info("这一章已经走完了。到「据点」页换个地方，或者回据点继续修行。")
            if st.button("返回据点"):
                st.session_state.story_page = "map"
                st.rerun()
        else:
            node = NODES[node_id]
            st.subheader(f"📖 {node['title']}")

            need_realm = int(node.get("realm", 0))
            node_map = node.get("map")
            blocked = []
            if st.session_state.realm_idx < need_realm:
                blocked.append(f"需境界【{REALMS[need_realm]['name']}】")
            if node_map and node_map not in st.session_state.unlocked_maps:
                blocked.append(f"需先抵达【{MAPS[node_map]['name']}】")
            if blocked:
                st.warning("这一段还接不上：" + "、".join(blocked) + "。")
                st.caption("先去「人物」页打坐攒灵气突破，或去「历练」刷材料。")
                if st.button("返回据点", use_container_width=True):
                    st.session_state.story_page = "map"
                    st.rerun()
                st.stop()

            # 正文：NODES 里 text 是段落列表
            text = node["text"]
            if isinstance(text, str):
                st.write(text)
            else:
                for para in text:
                    st.write(para)

            if node.get("converge") and node.get("converge_note"):
                st.caption(f"※ {node['converge_note']}")

            # 上一次选择的回执
            last_say = st.session_state.get("story_say")
            if last_say:
                st.info(last_say)
                st.session_state.story_say = None
            last_got = st.session_state.get("story_got")
            if last_got:
                st.success("获得：" + "、".join(last_got))
                st.session_state.story_got = None

            # ---------- 自由输入（放在选项上方）：AI 只负责归类为 A/B/C ----------
            st.divider()
            st.caption("💬 直接说你想怎么做，AI 会判断最接近下面哪一项")
            with st.form(key=f"free_{node_id}", clear_on_submit=True):
                txt = st.text_input(
                    "例如：跪下来求他原谅 / 先看看四周 / 直接动手",
                    label_visibility="collapsed",
                )
                submitted = st.form_submit_button("确认行动", use_container_width=True)

            if submitted:
                if not txt.strip():
                    st.warning("请先输入你想做的事。")
                else:
                    with st.spinner("正在理解你的意思…"):
                        key = classify_choice(
                            txt,
                            node["options"],
                            api_key=os.getenv("ARK_API_KEY"),
                            base_url=os.getenv("ARK_BASE_URL")
                            or "https://ark.cn-beijing.volces.com/api/v3",
                            model=os.getenv("STORY_CLASSIFY_MODEL")
                            or os.getenv("OPENAI_MODEL")
                            or "doubao-seed-1-6-250615",
                        )
                    if key is None:
                        st.warning(
                            "没能听懂你的意思。换个说法，或者直接点下面的选项。"
                        )
                    else:
                        picked = next(
                            (c for c in node["choices"] if c["key"] == key), None
                        )
                        if picked is not None:
                            apply_story_choice(picked)
                            st.rerun()

            # ---------- 固定选项 ----------
            st.divider()
            st.caption("🎯 或者直接点选一项")
            for i, choice in enumerate(node["choices"]):
                if st.button(choice["text"], key=f"ch_{i}", use_container_width=True):
                    apply_story_choice(choice)
                    st.rerun()

            st.divider()
            if st.button("返回据点"):
                st.session_state.story_page = "map"
                st.rerun()

    # ---------- 主界面：六大标签 ----------
    else:
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📍据点", "⚔️历练", "🔥炼宝", "🎒行囊", "🧍人物", "📜图鉴"])

        # ========== 1. 据点页 ==========
        with tab1:
            st.subheader("据点地图")
            realm_name = REALMS[st.session_state.realm_idx]["name"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("境界", realm_name)
            c2.metric("善恶", st.session_state.morality)
            c3.metric("第几天", st.session_state.game_day)
            c4.metric("今日第几时辰", st.session_state.shichen % SHICHEN_PER_DAY + 1)

            st.divider()
            cols = st.columns(3)
            map_keys = list(MAPS.keys())
            for i, mid in enumerate(map_keys):
                m = MAPS[mid]
                realm_ok = st.session_state.realm_idx >= m["realm_idx"]
                story_ok = map_story_ready(st.session_state.done_nodes, mid)
                with cols[i % 3]:
                    if not realm_ok:
                        st.button(
                            f"🔒 {m['name']}",
                            disabled=True,
                            key=f"map_lk_{mid}",
                            help=f"需【{REALMS[m['realm_idx']]['name']}】"
                        )
                    elif not story_ok:
                        st.button(
                            f"🔒 {m['name']}",
                            disabled=True,
                            key=f"map_lk_{mid}",
                            help="前一段剧情还没走完"
                        )
                    else:
                        st.session_state.unlocked_maps.add(mid)
                        if st.button(f"✅ {m['name']}", key=f"map_go_{mid}"):
                            st.session_state.current_map = mid
                            st.session_state.current_story_node = next_pending_node(mid)
                            st.rerun()

            st.divider()
            cur = MAPS[st.session_state.current_map]
            st.info(f"**{cur['name']}**\n\n{cur['desc']}")

            # 当前地图的小地点与探索进度
            st.caption("此地小地点")
            for aid in AREAS_BY_MAP.get(st.session_state.current_map, []):
                a = AREAS[aid]
                prog = st.session_state.area_progress.get(aid, 0)
                cleared = aid in st.session_state.area_boss_cleared
                tag = "已清剿" if cleared else ("首领可战" if prog >= 100 else f"探索 {prog}%")
                st.write(f"· **{a['name']}** — {tag}")
                st.caption(f"　{a['desc']}")

            st.divider()
            if st.button("进入当前地点剧情", type="primary", use_container_width=True):
                if st.session_state.current_story_node not in NODES:
                    st.session_state.current_story_node = next_pending_node(
                        st.session_state.current_map
                    )
                st.session_state.story_page = "story"
                st.rerun()
            st.caption("（还没开放的地点）" + "、".join(LOCKED_MAPS[:6]) + " …")

        # ========== 2. 历练页：探索 → 首领 → 扫荡 ==========
        with tab2:
            st.subheader("历练 · 探索")
            map_id = st.session_state.current_map
            m = MAPS[map_id]
            area_ids = AREAS_BY_MAP.get(map_id, [])

            if st.session_state.battle_state == "fighting":
                # ---------- 战斗中 ----------
                ename = st.session_state.current_enemy_name
                e = ENEMIES[ename]
                ps = player_stats()

                st.caption(f"⚔ 正在与【{ename}】交手　·　每回合 1 时辰")
                c1, c2 = st.columns(2)
                c1.metric("你的气血", f"{max(0, st.session_state.player_hp)}/{ps['hp']}")
                c2.metric(f"{ename}气血", f"{max(0, st.session_state.enemy_hp)}/{e['hp']}")
                st.caption(f"你的攻击 {ps['atk']}（装备 +{ps['eq_atk']}）　防御 {ps['def']}（装备 +{ps['eq_def']}）")

                log_html = "<div class='battle-log'>" + "".join(
                    f"<p>{line}</p>" for line in st.session_state.battle_log[-10:]
                ) + "</div>"
                st.markdown(log_html, unsafe_allow_html=True)

                st.divider()
                b1, b2, b3 = st.columns(3)
                if b1.button("出手攻击（1 时辰）", use_container_width=True):
                    tick_time(1)
                    dmg = max(1, ps["atk"] - e["def"])
                    st.session_state.enemy_hp -= dmg
                    st.session_state.battle_log.append(f"你一棒打出，造成 {dmg} 点伤害")
                    if st.session_state.enemy_hp <= 0:
                        finish_battle(True)
                    else:
                        dmg2 = max(1, e["atk"] - ps["def"])
                        st.session_state.player_hp -= dmg2
                        st.session_state.battle_log.append(f"{ename} 反击，你受到 {dmg2} 点伤害")
                        if st.session_state.player_hp <= 0:
                            finish_battle(False)
                    st.rerun()

                if b2.button("调息回气（2 时辰）", use_container_width=True):
                    tick_time(2)
                    heal = int(ps["hp"] * 0.25)
                    st.session_state.player_hp = min(ps["hp"], st.session_state.player_hp + heal)
                    st.session_state.battle_log.append(f"你退半步调息，气血 +{heal}")
                    dmg2 = max(1, e["atk"] - ps["def"])
                    st.session_state.player_hp -= dmg2
                    st.session_state.battle_log.append(f"{ename} 趁机攻来，你受到 {dmg2} 点伤害")
                    if st.session_state.player_hp <= 0:
                        finish_battle(False)
                    st.rerun()

                if b3.button("抽身退走（1 时辰）", use_container_width=True):
                    tick_time(1)
                    st.session_state.battle_log.append("你抽身退走，没有恋战")
                    st.session_state.battle_state = "end"
                    st.rerun()

            elif st.session_state.battle_state == "end":
                for line in st.session_state.battle_log[-4:]:
                    st.write(line)
                st.divider()
                if st.button("回到区域列表", use_container_width=True):
                    st.session_state.battle_state = "idle"
                    st.session_state.battle_log = []
                    st.rerun()

            else:
                # ---------- 区域列表 ----------
                st.caption(
                    f"当前地点：{m['name']}　·　探索一次 1 时辰、挑战首领 2 时辰、扫荡 5 时辰"
                )
                msg = st.session_state.pop("explore_msg", None)
                if msg:
                    st.success(msg)
                sweep_msg = st.session_state.pop("sweep_msg", None)
                if sweep_msg:
                    st.success(sweep_msg)

                if not area_ids:
                    st.info("此地暂无可历练之处。")
                for aid in area_ids:
                    a = AREAS[aid]
                    prog = int(st.session_state.area_progress.get(aid, 0))
                    cleared = aid in st.session_state.area_boss_cleared
                    realm_ok = st.session_state.realm_idx >= a["realm"]

                    with st.container(border=True):
                        head = f"**{a['name']}**　需【{REALMS[a['realm']]['name']}】"
                        if cleared:
                            head += "　✅ 已清剿"
                        st.write(head)
                        st.caption(a["desc"])
                        st.progress(prog / 100)
                        st.caption(
                            f"探索进度 {prog}%　·　小怪：{'、'.join(a['mobs'])}"
                            f"　·　首领：{a['boss']}"
                        )

                        if not realm_ok:
                            st.button(
                                f"境界不足（需{REALMS[a['realm']]['name']}）",
                                disabled=True, key=f"ar_lk_{aid}",
                                use_container_width=True,
                            )
                            continue

                        c1, c2, c3 = st.columns(3)
                        if c1.button("探索一次（1 时辰）", key=f"ex_{aid}", use_container_width=True):
                            tick_time(1)
                            gain = random.randint(10, 15)
                            st.session_state.area_progress[aid] = min(100, prog + gain)
                            roll = random.random()
                            if roll < 0.50:
                                mob = random.choice(a["mobs"])
                                st.session_state.explore_msg = (
                                    f"探索 +{gain}%，半路撞上【{mob}】！"
                                )
                                start_battle(mob, kind="mob", area=aid)
                            elif roll < 0.82:
                                mat = random.choice(a["materials"])
                                n = random.randint(1, 2)
                                add_materials({mat: n})
                                st.session_state.explore_msg = (
                                    f"探索 +{gain}%，在草里捡到 {mat}×{n}。"
                                )
                            else:
                                st.session_state.explore_msg = (
                                    f"探索 +{gain}%，这一趟什么也没碰上。"
                                )
                            st.rerun()

                        boss_ready = prog >= 100 and not cleared
                        if c2.button(
                            "挑战首领（2 时辰）", key=f"bs_{aid}",
                            disabled=not boss_ready, use_container_width=True,
                        ):
                            tick_time(2)
                            start_battle(a["boss"], kind="boss", area=aid)
                            st.rerun()

                        if c3.button(
                            "一键扫荡（5 时辰）", key=f"sw_{aid}",
                            disabled=not cleared, use_container_width=True,
                        ):
                            tick_time(5)
                            drops = {}
                            for mat in a["materials"]:
                                drops[mat] = random.randint(2, 4)
                            got = add_materials(drops)
                            qi_gain = max(1, QI_PER_SHICHEN[st.session_state.realm_idx] * 2)
                            st.session_state.qi += qi_gain
                            st.session_state.sweep_msg = (
                                f"扫荡完成：{'、'.join(got) or '空手'}　·　灵气 +{qi_gain}"
                            )
                            st.rerun()

                        if not cleared and prog < 100:
                            st.caption("探索进度满 100% 才能挑战首领。")

        # ========== 3. 炼宝页 ==========
        with tab3:
            st.subheader("炼宝 · 锻造")

            cur_tier = next(
                (t for t in FORGE_TIERS if t["level"] == st.session_state.forge_level), None
            )
            next_tier = next(
                (t for t in FORGE_TIERS if t["level"] == st.session_state.forge_level + 1), None
            )

            if cur_tier:
                st.success(f"已习得：**{cur_tier['name']}**（{cur_tier['desc']}）")
            else:
                st.warning("还没学过锻造术，无法自己炼器。")

            if next_tier:
                st.caption(
                    f"下一阶：**{next_tier['name']}**　消耗签到值 {next_tier['cost']}　—　{next_tier['desc']}"
                )
                if st.button(
                    f"学习「{next_tier['name']}」（签到值 {next_tier['cost']}）",
                    disabled=st.session_state.sign_points < next_tier["cost"],
                    use_container_width=True,
                ):
                    st.session_state.sign_points -= next_tier["cost"]
                    st.session_state.forge_level = next_tier["level"]
                    st.success(f"学会了「{next_tier['name']}」！")
                    st.rerun()
            else:
                st.caption("锻造术已至顶阶。")
            st.caption(f"当前签到值：{st.session_state.sign_points}")

            st.divider()
            st.caption("品质概率：凡品 89%　·　良品 10%（属性 ×1.25）　·　珍品 1%（属性 ×1.60）")
            forge_msg = st.session_state.pop("forge_msg", None)
            if forge_msg:
                st.success(forge_msg)

            for realm_idx in range(len(REALMS)):
                recipes = [r for r in EQUIP_RECIPES.values() if r["realm"] == realm_idx]
                if not recipes:
                    continue
                need_level = recipes[0]["forge_level"]
                tier_name = next(
                    (t["name"] for t in FORGE_TIERS if t["level"] == need_level), "入门锻造术"
                )
                with st.expander(
                    f"【{REALMS[realm_idx]['name']}】套装　·　"
                    + "、".join(r["name"] for r in recipes),
                    expanded=(realm_idx == st.session_state.realm_idx),
                ):
                    if st.session_state.forge_level < need_level:
                        st.info(f"需先习得「{tier_name}」")
                        continue
                    for r in recipes:
                        col1, col2 = st.columns([3, 1])
                        col1.write(f"**{r['name']}**【{r['type']}】")
                        col1.caption(
                            f"凡品：攻击 +{r['atk']}　防御 +{r['def']}　—　{r['desc']}"
                        )
                        mat_str = "，".join(f"{k}×{v}" for k, v in r["materials"].items())
                        lack = [
                            f"{k}缺{v - st.session_state.materials.get(k, 0)}"
                            for k, v in r["materials"].items()
                            if st.session_state.materials.get(k, 0) < v
                        ]
                        col1.caption(f"材料：{mat_str}" + (f"　（{'、'.join(lack)}）" if lack else ""))
                        if col2.button("炼制", key=f"forge_{r['name']}", disabled=bool(lack)):
                            for k, v in r["materials"].items():
                                st.session_state.materials[k] -= v
                            pity = st.session_state.craft_pity
                            q = roll_quality(pity["good"], pity["epic"])
                            if q == "凡品":
                                pity["good"] += 1
                                pity["epic"] += 1
                            elif q == "良品":
                                pity["good"] = 0
                                pity["epic"] += 1
                            else:
                                pity["good"] = 0
                                pity["epic"] = 0
                            mult = QUALITY_TABLE[q]["mult"]
                            item = {
                                "name": r["name"],
                                "quality": q,
                                "slot": r["type"],
                                "atk": int(round(r["atk"] * mult)),
                                "def": int(round(r["def"] * mult)),
                            }
                            st.session_state.equip_bag.append(item)
                            cur_eq = st.session_state.equip.get(r["type"])
                            tip = f"炼成【{q}】{r['name']}　攻击 +{item['atk']}　防御 +{item['def']}"
                            if cur_eq is None or (item["atk"] + item["def"]) > (
                                cur_eq.get("atk", 0) + cur_eq.get("def", 0)
                            ):
                                st.session_state.equip[r["type"]] = item
                                tip += "　→ 已自动装备"
                            st.session_state.forge_msg = tip
                            st.rerun()

        # ========== 4. 行囊页 ==========
        with tab4:
            st.subheader("行囊")
            tab_mat, tab_peach, tab_equip = st.tabs(["材料", "蟠桃", "装备"])

            with tab_mat:
                owns = {k: v for k, v in st.session_state.materials.items() if v}
                if not owns:
                    st.caption("还没有材料。去「历练」探索或打怪。")
                for k, v in st.session_state.materials.items():
                    if v:
                        st.write(f"{k}　×{v}")

            with tab_peach:
                for name, cfg in PEACHES.items():
                    with st.container(border=True):
                        col1, col2, col3 = st.columns([2, 2, 1])
                        col1.write(f"**{name}**")
                        col1.caption(f"灵气产出 ×{cfg['rate']}，持续 {cfg['duration']} 秒")
                        col2.write(f"持有：{st.session_state.peaches[name]}")
                        if col3.button("使用", key=f"use_{name}",
                                        disabled=st.session_state.peaches[name] <= 0):
                            st.session_state.peaches[name] -= 1
                            st.session_state.peach_buff = {
                                "name": name, "rate": cfg["rate"], "remain_sec": cfg["duration"]
                            }
                            st.success(f"使用了 {name}")
                            st.rerun()

            with tab_equip:
                st.caption("当前装备")
                for slot in ("武器", "护甲", "饰品"):
                    item = st.session_state.equip.get(slot)
                    with st.container(border=True):
                        if item:
                            color = QUALITY_TABLE[item["quality"]]["color"]
                            st.markdown(
                                f"{slot}：<b style='color:{color}'>【{item['quality']}】{item['name']}</b>"
                                f"　攻 +{item['atk']}　防 +{item['def']}",
                                unsafe_allow_html=True,
                            )
                        else:
                            st.caption(f"{slot}：未装备")

                st.divider()
                st.caption(f"已炼成 {len(st.session_state.equip_bag)} 件（点「换上」替换）")
                if not st.session_state.equip_bag:
                    st.caption("还没炼过装备。去「炼宝」页试试。")
                for i, item in enumerate(reversed(st.session_state.equip_bag)):
                    idx = len(st.session_state.equip_bag) - 1 - i
                    color = QUALITY_TABLE[item["quality"]]["color"]
                    c1, c2 = st.columns([3, 1])
                    c1.markdown(
                        f"<span style='color:{color}'>【{item['quality']}】{item['name']}</span>"
                        f"　{item['slot']}　攻 +{item['atk']}　防 +{item['def']}",
                        unsafe_allow_html=True,
                    )
                    if c2.button("换上", key=f"wear_{idx}"):
                        st.session_state.equip[item["slot"]] = item
                        st.rerun()

        # ========== 5. 人物页 ==========
        with tab5:
            st.subheader("人物修炼")
            realm = REALMS[st.session_state.realm_idx]
            next_realm = (
                REALMS[st.session_state.realm_idx + 1]
                if st.session_state.realm_idx < len(REALMS) - 1 else None
            )

            col1, col2 = st.columns(2)
            col1.metric("当前境界", realm["name"])
            col2.metric("善恶档位", karma_tier(st.session_state.morality)[0])

            st.divider()
            st.caption("灵气进度（灵气只从打坐与战斗中来）")
            progress = min(st.session_state.qi / realm["need_qi"], 1.0)
            st.progress(progress)
            st.write(f"{int(st.session_state.qi)} / {realm['need_qi']}")
            st.caption(
                f"打坐产出：每个时辰 {QI_PER_SHICHEN[st.session_state.realm_idx]} 点"
                f"（一天 12 时辰 = {QI_PER_SHICHEN[st.session_state.realm_idx] * SHICHEN_PER_DAY} 点）"
            )

            if next_realm:
                if st.button("尝试突破", type="primary", use_container_width=True,
                             disabled=st.session_state.qi < realm["need_qi"]):
                    st.session_state.qi -= realm["need_qi"]
                    st.session_state.realm_idx += 1
                    for mid, mp in MAPS.items():
                        if (st.session_state.realm_idx >= mp["realm_idx"]
                                and map_story_ready(st.session_state.done_nodes, mid)):
                            st.session_state.unlocked_maps.add(mid)
                    st.success(f"突破成功！当前境界：{next_realm['name']}")
                    st.rerun()
            else:
                st.info("已达最高境界")

            st.divider()
            st.subheader("修行时光（打坐）")
            st.caption(f"第 {st.session_state.game_day} 天　·　今日第 {st.session_state.shichen % SHICHEN_PER_DAY + 1} 时辰")
            d1, d2, d3, d4 = st.columns(4)
            sit_plans = [
                (d1, "打坐一个时辰", 1),
                (d2, "打坐一天", SHICHEN_PER_DAY),
                (d3, "打坐十天", SHICHEN_PER_DAY * 10),
                (d4, "打坐三十天", SHICHEN_PER_DAY * 30),
            ]
            for col, label, sc in sit_plans:
                if col.button(label, use_container_width=True):
                    tick_time(sc)
                    gained = qi_per_shichen() * sc
                    st.session_state.qi += gained
                    buff = st.session_state.get("peach_buff")
                    if buff:
                        buff["remain_sec"] -= sc * 10
                        if buff["remain_sec"] <= 0:
                            st.session_state.peach_buff = None
                    st.session_state.today_signed = False
                    st.success(f"{label}：{sc} 时辰过去，灵气 +{int(gained)}")
                    st.rerun()

            st.divider()
            st.subheader("每日签到")
            if st.button("签到（签到值 +5）", disabled=st.session_state.today_signed,
                         use_container_width=True):
                st.session_state.today_signed = True
                st.session_state.sign_points += 5
                st.session_state.peaches["普通蟠桃"] += 1
                st.success("签到成功！签到值 +5，普通蟠桃 ×1")
                st.rerun()
            st.caption(f"签到值：{st.session_state.sign_points}（学锻造术要用）")

            st.divider()
            with st.expander("详细属性"):
                ps = player_stats()
                st.write(f"气血上限：{ps['hp']}")
                st.write(f"真元上限：{realm['mp']}")
                st.write(f"总攻击：{ps['atk']}（基础 {realm['atk']} + 装备 {ps['eq_atk']}）")
                st.write(f"总防御：{ps['def']}（基础 {realm['def']} + 装备 {ps['eq_def']}）")
                st.write(f"游戏内第 {st.session_state.game_day} 天（共 {st.session_state.shichen} 时辰）")

        # ========== 6. 图鉴页 ==========
        with tab6:
            st.subheader("图鉴")
            tab_e, tab_eq, tab_m, tab_a = st.tabs(["敌人", "装备", "材料", "区域"])

            with tab_e:
                for name, e in ENEMIES.items():
                    with st.container(border=True):
                        tag = "首领" if e.get("boss") else "小怪"
                        st.write(f"**{name}**　〔{tag}·{e.get('area', '')}〕")
                        st.caption(
                            f"气血 {e['hp']} · 攻击 {e['atk']} · 防御 {e['def']}"
                            f" · 灵气 {e.get('qi', 0)}"
                        )
                        st.caption("掉落：" + "，".join(e["drop"].keys()))

            with tab_eq:
                for realm_idx in range(len(REALMS)):
                    recipes = [r for r in EQUIP_RECIPES.values() if r["realm"] == realm_idx]
                    if not recipes:
                        continue
                    st.caption(f"—— {REALMS[realm_idx]['name']} ——")
                    for r in recipes:
                        with st.container(border=True):
                            st.write(f"**{r['name']}**【{r['type']}】")
                            st.caption(f"凡品：攻 +{r['atk']}　防 +{r['def']}　—　{r['desc']}")
                            st.caption(
                                "材料：" + "，".join(f"{k}×{v}" for k, v in r["materials"].items())
                            )

            with tab_m:
                for name, desc in MATERIALS.items():
                    info = MATERIAL_INFO.get(name, {})
                    with st.container():
                        col1, col2 = st.columns([1, 3])
                        col1.write(name)
                        col2.caption(f"{desc}（产地：{'、'.join(info.get('from', [])) or '未知'}）")

            with tab_a:
                for map_id_key, aids in AREAS_BY_MAP.items():
                    st.caption(f"—— {MAPS[map_id_key]['name']} ——")
                    for aid in aids:
                        a = AREAS[aid]
                        cleared = aid in st.session_state.area_boss_cleared
                        st.write(
                            f"**{a['name']}**（需{REALMS[a['realm']]['name']}）"
                            + ("　✅ 已清剿" if cleared else "")
                        )
                        st.caption(
                            f"　小怪：{'、'.join(a['mobs'])}　首领：{a['boss']}"
                            f"　材料：{'、'.join(a['materials'])}"
                        )

# ==================== 支线1：三打白骨精 ====================
elif st.session_state.game_mode == "三打白骨精·经典支线":
    if "current_scene" not in st.session_state:
        st.session_state.current_scene = "scene_1"
    if "free_chat_history" not in st.session_state:
        st.session_state.free_chat_history = []

    current = SCENE_DATA[st.session_state.current_scene]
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
    for item in st.session_state.free_chat_history:
        with st.chat_message(item["role"]):
            st.write(item["content"])

    user_input = st.chat_input("自由输入，例如：和八戒搭话 / 问问这是哪")
    if user_input:
        story, pt, ct = get_chat_reply(user_input, current["text"])
        st.session_state.free_chat_history.append({"role": "user", "content": user_input})
        st.session_state.free_chat_history.append({"role": "assistant", "content": story})
        st.session_state.total_prompt += pt
        st.session_state.total_completion += ct
        st.rerun()

# ==================== 支线2：开放世界 ====================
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

# ========== 自动存档 ==========
if st.session_state.get("started"):
    auto_save()

# ---------------- Token统计 ----------------
st.info(f"输入Token：{st.session_state.total_prompt}｜输出Token：{st.session_state.total_completion}")
