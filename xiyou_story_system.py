# -*- coding: utf-8 -*-
"""
西游·回合制养成游戏 —— 剧情 / 地图 / 善恶值 / 意图识别 系统
==============================================================
特点：
1. 地图按境界解锁，已解锁的地图可以自由来回穿梭找材料。
2. 在据点页点某个地点 → 触发固定写好的文字剧情。
3. 每个剧情节点只有 2~3 个选项（不会超过 3 个，也不会只有 1 个）。
4. 玩家可以直接打字说话，AI 只负责"识别成 A/B/C"，绝不自己创作剧情。
5. 部分小节点是"汇流节点"：三个选项走法不同、说的话不同，但结果完全一样，
   只影响善恶值和几句氛围台词，主线不被改写。
6. 善恶值 -100 ~ +100，分五档，影响战斗加成、兑换价格、部分台词与结局评价。
本项目为纯逻辑模块，不 import streamlit，可被你的 xiyou_web.py 直接调用，
也可以单独用 python xiyou_story_system.py 在控制台试玩。
"""

import os
import random
import re

# ==========================================================
# 一、境界与地图
# ==========================================================

REALM_NAMES = ["凡胎", "开灵", "炼气", "筑基", "金丹", "地仙", "天仙", "金仙"]

# realm = 解锁所需境界下标（0 起）
MAPS = {
    "huaguoshan": {
        "name": "花果山",
        "realm": 0,
        "desc": "东胜神洲傲来国，十洲之祖脉，三岛之来龙。",
        "materials": ["兽骨", "灵木", "灵石"],
        "enemies": ["野山猴", "山涧妖狼", "混世魔王"],
        "entry_node": "hgs_chushi",
    },
    "nanshanbu": {
        "name": "南赡部洲",
        "realm": 2,
        "desc": "人间烟火之地，可学人礼、人话。",
        "materials": ["灵石", "麻布", "铁砂"],
        "enemies": ["剪径强人", "市井恶徒", "荒山野狼"],
        "entry_node": "ns_renjian",
    },
    "lingtai": {
        "name": "灵台方寸山",
        "realm": 2,
        "desc": "西牛贺洲仙山，山中自有斜月三星洞。",
        "materials": ["灵木", "妖丹", "仙露"],
        "enemies": ["守山灵兽", "师兄幻影", "山精"],
        "entry_node": "lt_shanmen",
    },
    "donghai": {
        "name": "东海龙宫",
        "realm": 4,
        "desc": "水晶为宫，珊瑚为林，海藏无数奇珍。",
        "materials": ["精铁", "鲛珠", "龙鳞"],
        "enemies": ["巡海夜叉", "鼍龙", "虾兵蟹将"],
        "entry_node": "dh_longgong",
    },
    "difu": {
        "name": "幽冥界",
        "realm": 4,
        "desc": "黄泉路、奈何桥、森罗殿，十殿阎君所居。",
        "materials": ["阴铁", "鬼火", "生死簿残页"],
        "enemies": ["牛头马面", "勾魂鬼使", "枉死城怨魂"],
        "entry_node": "df_xiaoming",
    },
    "nantianmen": {
        "name": "南天门",
        "realm": 5,
        "desc": "天庭门户，金光万道，瑞气千条。",
        "materials": ["天罡石", "云纹绸", "仙玉"],
        "enemies": ["增长天王部将", "天丁", "巡天力士"],
        "entry_node": "tt_zhaoan",
    },
    "pantaoyuan": {
        "name": "蟠桃园",
        "realm": 6,
        "desc": "三千六百株蟠桃，前中后三园，各有异香。",
        "materials": ["桃胶", "仙桃核", "瑶草"],
        "enemies": ["守园力士", "土地", "蟠桃树精"],
        "entry_node": "tt_pantao",
    },
    "doushuaigong": {
        "name": "兜率宫",
        "realm": 6,
        "desc": "太上老君炼丹之所，八卦炉火日夜不熄。",
        "materials": ["丹沙", "炉火石", "九转丹屑"],
        "enemies": ["看炉童子", "金银二角", "炉中火灵"],
        "entry_node": "tt_doushuai",
    },
    "lingxiao": {
        "name": "凌霄宝殿",
        "realm": 7,
        "desc": "玉帝临朝之所，诸天神将列班而立。",
        "materials": ["星辰砂", "天庭金铁", "御赐锦缎"],
        "enemies": ["雷部天将", "二郎神", "天兵大阵"],
        "entry_node": "tt_danao",
    },
}

# 后续取经路上的地点，全部显示"暂时未开放"
LOCKED_MAPS = [
    "南海普陀山", "广寒宫", "西天灵山", "五行山（后续）",
    "鹰愁涧", "高老庄", "流沙河", "火焰山",
    "女儿国", "车迟国", "狮驼岭", "比丘国",
]

# 进下一张地图，除了境界够，还要前一段剧情已经走完。
# 值 = 必须已经走完（选过选项）的剧情节点 id；None 表示开局就开。
MAP_UNLOCK_STORY = {
    "huaguoshan": None,
    "nanshanbu": "hgs_hai",      # 花果山：造筏出海
    "lingtai": "ns_qiaofu",      # 南赡部洲：樵夫指路
    "donghai": "hgs_huishi",     # 学成归来，打完混世魔王
    "difu": "dh_longgong",       # 龙宫取宝之后
    "nantianmen": "df_xiaoming", # 地府销簿之后
    "pantaoyuan": "tt_qitian",   # 封了齐天大圣，才派去管桃园
    "doushuaigong": "tt_pantao", # 蟠桃园之后
    "lingxiao": "tt_doushuai",   # 兜率宫盗丹之后
}

# ==========================================================
# 二、善恶值
# ==========================================================

KARMA_MIN, KARMA_MAX = -100, 100

KARMA_TIERS = [
    (60, 100, "慈悲", "你心存众生，草木亦感其温。"),
    (20, 59, "仁厚", "你行事有分寸，妖亦敬你三分。"),
    (-19, 19, "本真", "你不受善恶所拘，只循本心。"),
    (-59, -20, "桀骜", "你眼里容不得半分约束。"),
    (-100, -60, "凶戾", "你一动念，四野皆惊。"),
]


def karma_tier(karma):
    for lo, hi, name, line in KARMA_TIERS:
        if lo <= karma <= hi:
            return name, line
    return "本真", "你不受善恶所拘，只循本心。"


def karma_battle_modifier(karma):
    """善恶值对战斗的影响，返回倍率字典，直接乘到属性上。"""
    tier, _ = karma_tier(karma)
    if tier == "凶戾":
        return {"atk": 1.10, "crit": 1.08, "def": 0.92, "heal": 0.90}
    if tier == "桀骜":
        return {"atk": 1.06, "crit": 1.04, "def": 0.96, "heal": 1.00}
    if tier == "慈悲":
        return {"atk": 0.94, "crit": 1.00, "def": 1.10, "heal": 1.15}
    if tier == "仁厚":
        return {"atk": 0.98, "crit": 1.00, "def": 1.05, "heal": 1.08}
    return {"atk": 1.00, "crit": 1.00, "def": 1.00, "heal": 1.00}


def karma_shop_discount(karma):
    """善恶值对兑换价格的影响：善值高打折，恶值高加价（天庭通缉）。"""
    if karma >= 60:
        return 0.85
    if karma >= 20:
        return 0.92
    if karma <= -60:
        return 1.25
    if karma <= -20:
        return 1.10
    return 1.00


def add_karma(state, delta):
    state["karma"] = max(KARMA_MIN, min(KARMA_MAX, state.get("karma", 0) + delta))
    return state["karma"]


# ==========================================================
# 三、剧情节点数据
# --------------------------------------------------------
# 字段说明：
#   map        所属地图 id
#   realm      进入所需境界下标
#   title      节点标题
#   text       剧情正文（列表，逐段显示）
#   converge   True = 汇流节点：所有选项的 next 与奖励完全一致，
#              只有台词和善恶值不同，主线不可能被改掉
#   options    2~3 个选项
#     key       A / B / C
#     label     按钮文案
#     say       选了之后显示的一句反馈
#     karma     善恶值变化
#     keywords  离线识别用的关键词（AI 不可用时兜底）
#     reward    奖励：materials / peaches / sign / qi
#     next      下一个节点 id，None 表示回到据点
# ==========================================================

NODES = {}


def _node(nid, **kw):
    kw["id"] = nid
    NODES[nid] = kw


# ---------- 第一幕：花果山 ----------

_node(
    "hgs_chushi", map="huaguoshan", realm=0, title="灵石迸裂",
    text=[
        "东胜神洲，海外有一国土，名曰傲来国。国近大海，海中有一座花果山。",
        "山顶之上，有一块仙石，自开清浊而立。这一日，仙石迸裂，产一石卵，见风化作一只石猴。",
        "那猴才落地，便目运两道金光，射冲斗府，惊得三十三天之上的玉帝也垂目下望。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "拜了四方，谢天地生育之恩", "karma": 3,
         "keywords": ["拜", "谢", "感恩", "四方", "礼"],
         "say": "你四拜四方，眼底金光一点点收敛，像是有谁在很远的地方看着你。"},
        {"key": "B", "label": "先伏身落地，四下看看", "karma": 0,
         "keywords": ["看", "走", "落地", "观察", "四周"],
         "say": "你伏在石上，风从崖下上来，带着海的味道。这地方很大，很静。"},
        {"key": "C", "label": "攀上崖顶，朝天长啸一声", "karma": -2,
         "keywords": ["啸", "叫", "喊", "吼", "攀"],
         "say": "啸声撞上崖壁，惊起一片飞鸟。你觉得痛快，却也隐隐觉得，这声太长了些。"},
    ],
    reward_all={"qi": 20},
    next_all="hgs_pubu",
    converge_note="无论你怎样开场，石猴终究要走向那道瀑布。",
)

_node(
    "hgs_pubu", map="huaguoshan", realm=0, title="飞瀑之前",
    text=[
        "群猴顺涧爬山，直到源流之处，只见一股瀑布飞泉，如白虹倒挂。",
        "众猴拍手叫道：「那一个有本事的，钻进去寻个源头出来，不伤身体者，我等即拜他为王！」",
        "连呼三声，石猴从丛杂中跳出。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "瞑目蹲身，将身一纵，径跳入瀑布", "karma": 2,
         "keywords": ["跳", "纵身", "进去", "跃", "钻"],
         "say": "你闭了眼，水在耳边炸开，然后——忽然什么声音都没有了。"},
        {"key": "B", "label": "先掷一块石头进去，听水声辨虚实", "karma": 0,
         "keywords": ["石", "试探", "试试", "先看", "小心"],
         "say": "石头落进去，没有回声。你心里有数了，才慢慢往里走。"},
        {"key": "C", "label": "招呼众猴：要跳一起跳", "karma": 1,
         "keywords": ["一起", "众猴", "招呼", "大家"],
         "say": "众猴往后退了半步。你笑了一声，还是自己先进去了。"},
    ],
    next_all="hgs_shuilian",
    reward_all={"qi": 30},
    converge_note="瀑布后头，本来就没有水。",
)

_node(
    "hgs_shuilian", map="huaguoshan", realm=0, title="水帘洞天",
    text=[
        "那里边却无水无波，明明朗朗的一架桥梁。原来是座铁板桥，桥下之水倒挂流出去，遮闭了桥门。",
        "再走再看，却似有人家住处一般：石锅、石灶、石碗、石盆、石床、石凳，一应俱全。",
        "中间一块石碣，镌着十个大字：「花果山福地，水帘洞洞天」。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "引众猴入洞，共分此福地", "karma": 4,
         "keywords": ["分", "大家", "一起", "众猴", "共享"],
         "say": "众猴进来，抢盆夺碗，占灶争床，闹成一团。你坐在石床上看着，忽然觉得这洞该有个人管着。"},
        {"key": "B", "label": "先立规矩：洞中诸物，各归其位", "karma": 1,
         "keywords": ["规矩", "秩序", "管理", "立", "分配"],
         "say": "你把东西一件件摆回去。众猴安静下来，看你的眼神变了。"},
        {"key": "C", "label": "独占石床，命众猴不得近前", "karma": -4,
         "keywords": ["独占", "不许", "我的", "赶", "独占"],
         "say": "众猴退到桥头，蹲着，谁也没说话。洞中很亮，也很冷。"},
    ],
    reward_all={"materials": {"灵木": 3}, "qi": 40},
    next_all="hgs_qiusheng",
    converge_note="众猴终究拜他为王，称「美猴王」。",
)

_node(
    "hgs_qiusheng", map="huaguoshan", realm=1, title="忽然一悲",
    text=[
        "美猴王在花果山享乐天真，已三五百载。",
        "一日与群猴喜宴之间，忽然忧恼，堕下泪来。众猴慌忙问：「大王何为烦恼？」",
        "猴王道：「我虽在欢喜处，却有一日还要归阎王老子管着，一旦身亡，可不枉生世界之中。」",
        "座下一只通背猿猴跳出来道：「大王若是这般远虑，如今五虫之内，唯有三等名色，不受阎王老子所管——佛、仙、神圣。」",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "决意远涉天涯，访此三者，学不老长生", "karma": 3,
         "keywords": ["求", "长生", "学", "去", "寻"],
         "say": "你说这话的时候，声音不大，众猴却都不闹了。"},
        {"key": "B", "label": "问那猿猴：此三者，居于何处", "karma": 1,
         "keywords": ["哪里", "何处", "怎么去", "问"],
         "say": "猿猴道：「只在阎浮世界之中，古洞仙山之内。」你把这句话记下了。"},
        {"key": "C", "label": "笑道：且再享乐几年，何必想这些", "karma": -1,
         "keywords": ["享乐", "不必", "以后", "不急", "管他的"],
         "say": "众猴欢呼起来。可是夜里你醒来，还是听见山门外头，有水一直往东流。"},
    ],
    next_all="hgs_hai",
    reward_all={"qi": 60},
    converge_note="无论今夜你怎么想，明日木筏还是扎了起来。",
)

_node(
    "hgs_hai", map="huaguoshan", realm=1, title="造筏出海",
    text=[
        "次日，众猴为你伐木造筏，取竹作篙，备了些果品行李。",
        "你独登筏，尽力撑开，乘风破浪，径往南赡部洲而去。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "只身出海，不留一人", "karma": 2,
         "keywords": ["一个", "独自", "自己", "独"],
         "say": "竹篙一点，岸退得很快。回头时，满山的猴子都变成了很小的一簇。"},
        {"key": "B", "label": "带两只小猴同行", "karma": 1,
         "keywords": ["带", "同行", "两个", "一起走"],
         "say": "两只小猴上了筏，第二天就晕得站不起来。到岸之前，你把它们送回了一片沙洲。"},
        {"key": "C", "label": "顺手把邻洞的筏拖走，省力些", "karma": -3,
         "keywords": ["抢", "拖", "别人的", "拿", "省力"],
         "say": "筏是好的，只是绳索上有别人磨出的旧痕。你没多看。"},
    ],
    reward_all={"materials": {"灵木": 2}, "qi": 80},
    next_all="ns_renjian",
    converge_note="海路八九年，终究上了岸。",
)

# ---------- 第二幕：南赡部洲 ----------

_node(
    "ns_renjian", map="nanshanbu", realm=2, title="人间烟火",
    text=[
        "你在南赡部洲串长城、游小县，学人礼、学人话，一晃八九年。",
        "这一日城中施舍粥饭，人挤得很。你站在长队里，前面一个老妇被人推倒，粥洒了一地。",
    ],
    converge=False,
    options=[
        {"key": "A", "label": "扶起老妇，把自己那份粥给她", "karma": 5,
         "keywords": ["扶", "帮", "给", "照顾", "老妇"],
         "say": "老妇抬头看你半晌，说了句「你也饿」。你摇头。她没再说什么，只把碗端得很稳。",
         "reward": {"materials": {"灵石": 3}}},
        {"key": "B", "label": "退到一边，看这些人怎么行事", "karma": 0,
         "keywords": ["看", "不管", "旁观", "退", "观察"],
         "say": "你在墙根下站了半日，看人推人、人扶人。你觉得人这东西，比山里的猴难懂。",
         "reward": {}},
        {"key": "C", "label": "抢过两碗，先吃饱再说", "karma": -5,
         "keywords": ["抢", "夺", "吃", "抢食", "先吃"],
         "say": "粥很烫，你三两下就喝完。回头看，那老妇还坐在地上。你忽然有点不想在这城里待了。",
         "reward": {"materials": {"灵石": 6}}},
    ],
    next_all="ns_qiaofu",
)

_node(
    "ns_qiaofu", map="nanshanbu", realm=2, title="樵夫指路",
    text=[
        "忽见一座高山，山势秀丽。你正疑惑，听得林深之处有人歌唱，词意甚妙。",
        "走近看时，是一个樵夫，正砍柴。他见你生得古怪，也不惧，只笑问：「你从何处来？」",
        "他说：「此山叫做灵台方寸山。山中有座斜月三星洞，那洞中有一个神仙，称名须菩提祖师。」",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "深深一礼，请问山上还有几里路", "karma": 2,
         "keywords": ["礼", "谢", "问路", "多远", "几里"],
         "say": "樵夫指了个方向：「不远了。只是这条路，走过去的人少，走回来的人更少。」"},
        {"key": "B", "label": "疑他诓骗，绕着山路自己走", "karma": -1,
         "keywords": ["不信", "怀疑", "自己走", "绕"],
         "say": "你在山里转了三天，才看见那条被人踩出来的窄路。樵夫早已不见。"},
        {"key": "C", "label": "解下一物相赠，答谢指点", "karma": 3,
         "keywords": ["赠", "送", "谢", "礼物"],
         "say": "樵夫接过，掂了掂，塞回你手里：「我一个砍柴的，要这个做什么。你留着，路上有用。」"},
    ],
    reward_all={"qi": 120},
    next_all="lt_shanmen",
    converge_note="路就在那里，谁指都一样。",
)

# ---------- 第三幕：灵台方寸山 ----------

_node(
    "lt_shanmen", map="lingtai", realm=3, title="斜月三星洞",
    text=[
        "洞门紧闭。你没敢敲门，只在门外蹲着。",
        "忽听得「吱呀」一声，一个仙童出来，高声叫道：「什么人在此骚扰？」",
        "你整衣上前：「弟子乃东胜神洲傲来国花果山水帘洞人氏，特来拜见祖师，求个长生之道。」",
        "那祖师在台上端坐，问你：「你是那方人氏？且说个乡贯姓名，再拜。」",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "据实相告：我为求道而来，无他念头", "karma": 2,
         "keywords": ["求道", "实话", "长生", "如实"],
         "say": "祖师看你一眼：「你这猴子，倒还老实。」"},
        {"key": "B", "label": "直言：我要求的是长生，也求神通", "karma": 1,
         "keywords": ["神通", "本事", "法力", "两个都要"],
         "say": "祖师笑了一声：「贪心的，往往学得快。」"},
        {"key": "C", "label": "扯个谎：我是奉玉帝旨意下界的", "karma": -4,
         "keywords": ["谎", "骗", "玉帝", "旨意", "编"],
         "say": "祖师不笑了，看了你很久，才说：「你身上没有天庭的气。进来罢。」"},
    ],
    next_all="lt_zajian",
    reward_all={"qi": 200},
    converge_note="无论你怎么说，祖师都收了这只猴子。",
)

_node(
    "lt_zajian", map="lingtai", realm=3, title="七年杂役",
    text=[
        "你在洞中住了下来，每日扫地锄园、养花修树、寻柴燃火、挑水运浆。",
        "众师兄常在廊下笑你：「一个猴子，也来学大道。」",
        "这一夜又是轮到你挑水。井台结了冰，缸里空空。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "默默挑满，不去争辩", "karma": 2,
         "keywords": ["默默", "挑", "不争", "忍", "做"],
         "say": "你挑了一夜，天亮时缸满了。没人道谢，你也没指望。"},
        {"key": "B", "label": "与师兄暗中较劲，看谁挑得多", "karma": 0,
         "keywords": ["比", "较劲", "争", "谁多"],
         "say": "你们俩一夜下来都累得直不起腰，缸里水多得溢出来。第二天又都笑。"},
        {"key": "C", "label": "把活推给新来的小师弟", "karma": -3,
         "keywords": ["推", "偷懒", "让别人", "不干"],
         "say": "小师弟接了担子，一句话没说。你在廊下站了一会，忽然觉得这七年很长。"},
    ],
    reward_all={"qi": 300},
    next_all="lt_sangeng",
    converge_note="七年期满，祖师终究要传道了。",
)

_node(
    "lt_sangeng", map="lingtai", realm=3, title="三更传道",
    text=[
        "祖师盘上高台，讲了一阵，忽然问：「悟空，你如今想学些什么道？」",
        "他说了「术」「流」「静」「动」几门，你都摇头。祖师跳下高台，把戒尺在案上敲了三下，倒背着手走入里面，将中门关了。",
        "众师兄埋怨道：「你这猴子，十分无礼！」你却只是笑——三下，是三更；中门关，是从后门进。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "三更时分，跪在后门外，静静等候", "karma": 3,
         "keywords": ["跪", "等", "三更", "后门", "候"],
         "say": "祖师开窗看见你，眼里有一点笑意：「你果然识得我盘中暗谜。」"},
        {"key": "B", "label": "提前半个时辰就到了", "karma": 1,
         "keywords": ["提前", "早到", "先到"],
         "say": "你在门外站了半个时辰，露水打湿了肩。祖师开门时愣了一下：「你倒急。」"},
        {"key": "C", "label": "故意迟来，看祖师会不会走", "karma": -2,
         "keywords": ["故意", "迟", "晚到", "试试"],
         "say": "你到的时候，窗还开着。祖师没回头：「再晚一步，这门就关了。」"},
    ],
    next_all="lt_biantong",
    reward_all={"qi": 800},
    converge_note="长生妙诀、七十二变、筋斗云，都在这三个夜里。",
)

_node(
    "lt_biantong", map="lingtai", realm=3, title="松树之变",
    text=[
        "春归夏至，你在洞里修行，已通法性。",
        "这日众师兄在松树下说闲话：「悟空，你学的那般本事，可演一个与我们看看？」",
        "你动了念头，捻着诀，摇身一变，就变做一棵松树。众师兄拍手叫好，惊动了祖师。",
        "祖师喝：「你等在此嚷什么？」问明缘由，便道：「你这猴子，卖弄精神，我也不罪你，你且去罢。」",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "跪下叩头：弟子再不敢了，只求随侍左右", "karma": 3,
         "keywords": ["跪", "求", "留下", "不敢", "留下"],
         "say": "祖师扶你起来，只说了半句：「你这去，定生不良……罢了。」"},
        {"key": "B", "label": "分辩：不是弟子卖弄，是师兄们起哄", "karma": 0,
         "keywords": ["辩解", "不是", "师兄", "他们"],
         "say": "祖师摇头：「你既知是他们起哄，为何还要变？」你答不上来。"},
        {"key": "C", "label": "赌气一顿，转身便走", "karma": -3,
         "keywords": ["走", "赌气", "不说", "转身"],
         "say": "你走出山门，回头看了一眼，门已经关了。风把松针吹到你肩上。"},
    ],
    reward_all={"qi": 1200},
    next_all="hgs_huishi",
    converge_note="无论如何，这猴子都要下山了。",
)

# ---------- 第四幕：归来与龙宫、地府 ----------

_node(
    "hgs_huishi", map="huaguoshan", realm=4, title="混世魔王",
    text=[
        "你一个筋斗云回花果山，落在水帘洞前，只见洞口冷清，猴子们缩在桥下。",
        "众猴哭道：「大王，自你去后，来了个混世魔王，占了我等水帘洞，掳了许多猴儿去做奴仆。」",
        "那魔王身高三丈，腰阔十围，手持一口大刀，正坐在你的石床上。",
    ],
    converge=True,
    battle=True,
    options=[
        {"key": "A", "label": "独身直入，与魔王正面一战", "karma": 3,
         "keywords": ["单挑", "正面", "一个人", "打"],
         "say": "魔王刀光一起，你抬手迎了上去，棒风扫塌了半边洞壁。",
         "battle": {"enemy": "混世魔王", "hp": 900, "atk": 60, "def": 30}},
        {"key": "B", "label": "先召众猴，四面包围", "karma": 1,
         "keywords": ["围", "叫上", "猴子", "一起打", "包围"],
         "say": "猴群从四面涌出，喊声在山谷里折了回来。",
         "battle": {"enemy": "混世魔王", "hp": 780, "atk": 55, "def": 26}},
        {"key": "C", "label": "纵火烧洞，逼他出来", "karma": -3,
         "keywords": ["火", "烧", "放火"],
         "say": "你吹出一口真火，洞口燃起来，热气把人往外推。",
         "battle": {"enemy": "混世魔王", "hp": 700, "atk": 58, "def": 22}},
    ],
    reward_all={"materials": {"兽骨": 8, "妖丹": 2, "灵石": 20}, "qi": 1500},
    next_all="dh_longgong",
    converge_note="魔王伏诛，水帘洞重归猴群。",
)

_node(
    "dh_longgong", map="donghai", realm=4, title="定海神针",
    text=[
        "你嫌手中兵器不趁手。老猴道：「咱们这铁板桥下，直通东海龙宫。大王既有神通，何不去龙宫寻一件兵器？」",
        "你捻着避水诀，分开水头，直入东海。龙王敖广慌忙出迎。",
        "你说明了来意，龙王命人抬出一杆九股叉，又抬出一柄方天戟，你都嫌轻。",
    ],
    converge=True,
    battle=True,
    options=[
        {"key": "A", "label": "以礼相求：只求一件趁手兵器，不敢多取", "karma": 3,
         "keywords": ["礼", "相求", "客气", "求"],
         "say": "你把来意说得很客气，夜叉却先动了手。",
         "battle": {"enemy": "巡海夜叉", "hp": 600, "atk": 50, "def": 20}},
        {"key": "B", "label": "逞强试宝：把龙宫兵器都试一遍", "karma": 0,
         "keywords": ["试", "都试", "逞强", "看看"],
         "say": "兵器一件件抬上来，廊下的虾兵越站越多。",
         "battle": {"enemy": "巡海夜叉", "hp": 700, "atk": 55, "def": 24}},
        {"key": "C", "label": "不问自取，直取定海神针", "karma": -4,
         "keywords": ["直接拿", "不问", "抢", "夺取"],
         "say": "你不等他们再说一句，径直往海藏深处去了。",
         "battle": {"enemy": "鼍龙", "hp": 820, "atk": 62, "def": 30}},
    ],
    reward_all={"materials": {"精铁": 6, "鲛珠": 3, "龙鳞": 2}, "qi": 2500},
    next_all="df_xiaoming",
    converge_note="那根定海神针铁，被你握在手里，粗如碗口，长丈二，重一万三千五百斤。",
)

_node(
    "df_xiaoming", map="difu", realm=4, title="勾销生死簿",
    text=[
        "一日你与群猴宴饮，酩酊大醉，忽见两人拿一张批文，上有「孙悟空」三字，走近身，不容分说，套上绳就把你魂灵儿索了去。",
        "你直入森罗殿，十殿阎君慌忙作揖。",
        "你道：「我老孙修了仙道，与天同寿，怎么还要你等来勾？」判官捧出生死簿，翻开一看：猴属之类，魂字一千三百五十号，孙悟空，天产石猴，该寿三百四十二岁。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "只勾猴属名号，余者一字不动", "karma": 4,
         "keywords": ["只勾", "猴", "不乱", "只改"],
         "say": "笔尖落下，猴类一栏尽数涂去。判官松了口气。"},
        {"key": "B", "label": "勾尽猴属，顺手添了几笔别的", "karma": 0,
         "keywords": ["乱", "添", "随便", "顺手"],
         "say": "薄上墨痕乱七八糟。十殿阎君互相看了一眼，谁都没敢出声。"},
        {"key": "C", "label": "把生死簿尽数撕毁，一笔不留", "karma": -5,
         "keywords": ["撕", "毁", "全部", "一把"],
         "say": "纸屑在殿中飞。你摔笔而去，身后是三十三重地府的死寂。"},
    ],
    reward_all={"materials": {"阴铁": 4, "鬼火": 2, "生死簿残页": 1}, "qi": 4000},
    next_all="tt_zhaoan",
    converge_note="自此猴属多长寿。龙王与阎王各具表文，上奏玉帝。",
)

# ---------- 第五幕：天庭 ----------

_node(
    "tt_zhaoan", map="nantianmen", realm=5, title="弼马温",
    text=[
        "玉帝览表，正要遣将擒拿，班中闪出太白金星，奏道：「臣愿招安。」",
        "金星来到花果山，宣了旨意。你随他上天，玉帝授你「弼马温」之职，在天马监里看管天马。",
        "监丞、监副每日点卯，把草料、饮水、蹄铁都推给你。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "认真养马，把天马喂得膘肥体壮", "karma": 3,
         "keywords": ["认真", "养马", "喂", "用心"],
         "say": "半个月后，天马一匹匹油光水亮，见了你就凑过来。"},
        {"key": "B", "label": "按规矩点卯，不多不少", "karma": 0,
         "keywords": ["按规矩", "应付", "混", "正常"],
         "say": "日子过得很快，也很平。你没多问过一句闲话。"},
        {"key": "C", "label": "不耐烦，鞭打天马出气", "karma": -3,
         "keywords": ["打", "鞭", "出气", "脾气"],
         "say": "马厩里一片嘶鸣。第二天监丞看你的眼神，像在看一只野兽。"},
    ],
    next_all="tt_qitian",
    reward_all={"qi": 6000},
    converge_note="酒席间你问：「我这弼马温，是个什么官衔？」众人道：「没品，末等。」你一脚踢翻桌子，反下天宫。",
)

_node(
    "tt_qitian", map="nantianmen", realm=6, title="齐天大圣",
    text=[
        "你回到花果山，自封「齐天大圣」，立起旌旗。玉帝遣李天王与哪吒来擒，被你打得大败。",
        "太白金星又奏：「不如就封他个齐天大圣，有官无禄，养在天庭，收他的邪心。」",
        "玉帝准奏，命造齐天大圣府。府中安静，四下有仙鹤往来。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "广交天仙星君，闲时与他们饮酒论道", "karma": 3,
         "keywords": ["交", "朋友", "往来", "喝酒", "论道"],
         "say": "三清四帝、二十八宿，渐渐都认得这只猴子。你叫他们兄弟，他们也应。"},
        {"key": "B", "label": "闭门自守，只在府中修行", "karma": 0,
         "keywords": ["闭门", "独自", "修行", "不出门"],
         "say": "门外的热闹你没去，门内的清静也没人打扰你。"},
        {"key": "C", "label": "四处挑衅，专找天将比试", "karma": -4,
         "keywords": ["挑衅", "比试", "找茬", "打"],
         "say": "天庭里渐渐传开一句话：那猴子不好惹。"},
    ],
    reward_all={"materials": {"天罡石": 5, "仙玉": 3}, "qi": 9000},
    next_all="tt_pantao",
    converge_note="玉帝见你无事，命你代管蟠桃园。",
)

_node(
    "tt_pantao", map="pantaoyuan", realm=6, title="蟠桃园",
    text=[
        "蟠桃园里有三千六百株：前面一千二百株，花微果小，三千年一熟；中间一千二百株，层花甘实，六千年一熟；后面一千二百株，紫纹细核，九千年一熟。",
        "土地神反复叮嘱：「这果子，是要开蟠桃会用的。」",
        "园中只有你一个。果香浮在枝上，压得人喘不过气。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "只摘一枚小的，尝个味道就罢", "karma": 1,
         "keywords": ["一个", "尝", "一枚", "少"],
         "say": "小桃入口，喉咙里像有一线凉泉落下去。你把核埋回了土里。",
         "reward": {"peaches": {"普通蟠桃": 1}}},
        {"key": "B", "label": "拣熟透的吃了几枚，核收在袖里", "karma": -2,
         "keywords": ["吃几", "几枚", "熟", "几颗"],
         "say": "你吃了三枚。衣袖沉甸甸的，都是桃核。",
         "reward": {"peaches": {"普通蟠桃": 2, "千年蟠桃": 1}}},
        {"key": "C", "label": "尽食后园大桃，饱了就变作小人睡在枝上", "karma": -5,
         "keywords": ["全吃", "尽", "吃饱", "很多", "都吃"],
         "say": "后园几乎空了。你变作二寸小人，抱着枝叶睡去。",
         "reward": {"peaches": {"千年蟠桃": 2, "万年蟠桃": 1}}},
    ],
    next_all="tt_doushuai",
    reward_all={"qi": 12000},
    converge_note="七仙女来摘桃，见园中空空，惊叫着去禀王母。",
)

_node(
    "tt_doushuai", map="doushuaigong", realm=6, title="兜率宫的金丹",
    text=[
        "瑶池蟠桃会没请你。你变作赤脚大仙模样，混进瑶池，见席面未开，酒香满殿。",
        "你喝光了仙酒，又误入兜率宫。太上老君正与燃灯古佛讲道，宫中无一人。",
        "只见丹炉之旁，五个葫芦里都是炼就的金丹。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "只取一粒，其余原样放回", "karma": 1,
         "keywords": ["一粒", "一个", "少拿"],
         "say": "一粒丹入腹，丹田像被火燎了一下，随即通体清凉。你把葫芦摆回原位。"},
        {"key": "B", "label": "尽数吃光，把葫芦揣在身上", "karma": -3,
         "keywords": ["吃完", "全部", "都吃", "拿走"],
         "say": "五葫芦都空了。你把葫芦串在腰上，摇摇晃晃地出门。"},
        {"key": "C", "label": "吃完还不算，临走把炉火踢翻", "karma": -5,
         "keywords": ["踢", "砸", "炉", "放火", "翻"],
         "say": "炉火泼在丹房的青砖上，一直烧到廊下。整座兜率宫都在亮。"},
    ],
    reward_all={"materials": {"丹沙": 6, "九转丹屑": 3}, "qi": 16000},
    next_all="tt_danao",
    converge_note="你自知闯祸，一个筋斗云回了花果山。玉帝大怒，命十万天兵下界。",
)

_node(
    "tt_danao", map="lingxiao", realm=7, title="大闹天宫",
    text=[
        "九曜星、四天王、二十八宿，围山十重。你一条金箍棒，东打西击，无一人能近。",
        "观音举荐二郎神。二郎与你斗法，变化不休，三百余合不分胜负。",
        "太上老君在高处，悄悄取下一个金钢琢，往下一掷，正打在你天灵上。你跌了一跤，被众神按住。",
        "刀砍斧剁、雷劈火烧，皆不能伤。老君把你推入八卦炉，炼了七七四十九日。",
        "那一日炉盖开处，你跳出丹炉，一脚踢倒炉鼎——火眼金睛已成。",
    ],
    converge=True,
    battle=True,
    options=[
        {"key": "A", "label": "直取凌霄殿，只问玉帝一句「凭什么」", "karma": 3,
         "keywords": ["凌霄", "玉帝", "直接", "问"],
         "say": "你一路直上，棒指凌霄，殿前的幢幡都被风带得打卷。",
         "battle": {"enemy": "雷部天将", "hp": 4000, "atk": 180, "def": 90}},
        {"key": "B", "label": "先破南天门，一路打到通明殿", "karma": 1,
         "keywords": ["南天门", "一路", "打上去", "破"],
         "say": "南天门大开，天兵如潮水一般涌出来。",
         "battle": {"enemy": "二郎神", "hp": 3600, "atk": 190, "def": 100}},
        {"key": "C", "label": "沿途纵火，把天庭烧个干净", "karma": -6,
         "keywords": ["烧", "火", "纵火", "毁"],
         "say": "火一路烧上去，云都红了半边。",
         "battle": {"enemy": "天兵大阵", "hp": 3200, "atk": 175, "def": 85}},
    ],
    reward_all={"materials": {"星辰砂": 8, "天庭金铁": 5}, "qi": 30000},
    next_all="tt_wuxing",
    converge_note="打到通明殿里、灵霄殿外，三十六员雷将围住你，却近不得身。",
)

_node(
    "tt_wuxing", map="lingxiao", realm=7, title="五行山",
    text=[
        "玉帝传旨，请西天如来。如来与你打赌：你若一个筋斗翻出他的手掌心，便把天宫让与你。",
        "你翻出去，见五根肉红柱子撑着一股青气，就在中间柱子上写了「齐天大圣，到此一游」，还撒了一泡猴尿。",
        "如来翻掌一扑，把你推出西天门外，五指化作金木水火土五座联山，号「五行山」，轻轻把你压住。",
        "山门下，一张帖子帖着六个金字：唵嘛呢叭咪吽。",
    ],
    converge=True,
    options=[
        {"key": "A", "label": "在山下静候，等一个来揭帖的人", "karma": 4,
         "keywords": ["等", "静", "候", "不动"],
         "say": "五百年很长。你听见风从山那边过来，也听见有人在对你说：「莫慌。」"},
        {"key": "B", "label": "挣一挣，看能不能把山掀翻", "karma": 0,
         "keywords": ["挣", "掀", "试试", "动"],
         "say": "山晃了一下，土石落下来，又稳稳压住。你笑了一声，便不再挣了。"},
        {"key": "C", "label": "破口大骂，把如来祖师大骂一场", "karma": -4,
         "keywords": ["骂", "恨", "不服", "咒"],
         "say": "骂声在山谷里来回撞。骂到后来，连你自己也听不清在骂什么。"},
    ],
    reward_all={"materials": {"五行山土": 1}, "qi": 50000},
    next_all=None,
    converge_note="第一幕终。第二幕：取经人。",
)

# ==========================================================
# 四、剧情引擎
# ==========================================================


def node_unlocked(state, node):
    realm_ok = state.get("realm_index", 0) >= node.get("realm", 0)
    return realm_ok


def map_unlocked(state, map_id):
    m = MAPS.get(map_id)
    if not m:
        return False
    return state.get("realm_index", 0) >= m["realm"]


def can_enter_map(state, map_id):
    return map_unlocked(state, map_id)


def travel_to(state, map_id):
    """地图之间自由穿梭（已解锁即可）。"""
    if not map_unlocked(state, map_id):
        m = MAPS[map_id]
        need = REALM_NAMES[m["realm"]]
        return False, f"「{m['name']}」需达到【{need}】方可前往。"
    state["map"] = map_id
    return True, f"已抵达「{MAPS[map_id]['name']}」。"


def start_node(state, node_id):
    node = NODES.get(node_id)
    if not node:
        return False, "该剧情不存在。"
    if not node_unlocked(state, node):
        need = REALM_NAMES[node["realm"]]
        return False, f"此段剧情需达到【{need}】。"
    state["current_node"] = node_id
    return True, ""


def apply_reward(state, reward):
    """统一发奖：材料 / 蟠桃 / 签到值 / 灵气。"""
    if not reward:
        return []
    got = []
    if "materials" in reward:
        for k, v in reward["materials"].items():
            state.setdefault("materials", {})
            state["materials"][k] = state["materials"].get(k, 0) + v
            got.append(f"{k} ×{v}")
    if "peaches" in reward:
        for k, v in reward["peaches"].items():
            state.setdefault("peaches", {})
            state["peaches"][k] = state["peaches"].get(k, 0) + v
            got.append(f"{k} ×{v}")
    if "qi" in reward:
        state["qi"] = state.get("qi", 0) + reward["qi"]
        got.append(f"灵气 +{reward['qi']}")
    if "sign" in reward:
        state["sign_value"] = state.get("sign_value", 0) + reward["sign"]
        got.append(f"签到值 +{reward['sign']}")
    return got


def choose_option(state, node_id, key):
    """
    处理一次选择，返回结果字典：
    {
      "ok": True,
      "say": 选项台词,
      "karma": 善恶值变化后的值,
      "rewards": [奖励文本],
      "next": 下一节点 id 或 None,
      "battle": 需要战斗时的配置 或 None,
    }
    """
    node = NODES[node_id]
    opt = next((o for o in node["options"] if o["key"] == key.upper()), None)
    if opt is None:
        return {"ok": False, "msg": "只能在 A / B / C 中选择。"}

    # 善恶值
    delta = opt.get("karma", 0)
    add_karma(state, delta)

    # 记录完成
    done = state.setdefault("done_nodes", [])
    if node_id not in done:
        done.append(node_id)

    # 奖励：选项有 reward 就用选项的，否则用节点的统一奖励
    reward = opt.get("reward", node.get("reward_all"))
    rewards = apply_reward(state, reward)

    # 下一节点：汇流节点强制走统一出口，主线不可能被改写；
    # 非汇流节点若选项自带 next 则用它，否则回落到节点统一出口 next_all
    if node.get("converge"):
        nxt = node.get("next_all")
    else:
        nxt = opt.get("next") or node.get("next_all")

    state["current_node"] = nxt
    return {
        "ok": True,
        "say": opt.get("say", ""),
        "karma_delta": delta,
        "karma": state["karma"],
        "tier": karma_tier(state["karma"])[0],
        "rewards": rewards,
        "next": nxt,
        "battle": opt.get("battle"),
    }


# ==========================================================
# 五、AI 意图识别（只做分类，绝不创作）
# ==========================================================
#
# 设计原则：
#   - 模型只允许输出 A / B / C / NONE 四个 token
#   - 只识别玩家这句话"最接近哪个选项"，不生成任何新剧情、不新增选项
#   - 识别不出来就返回 NONE，让玩家重新选，绝不让 AI 自己续写
#   - 系统不联网时自动降级为关键词匹配（keywords 字段）

_CLASSIFY_SYSTEM = """你是一个严格的选项分类器，服务于一个文字游戏。
【你的唯一任务】
读取玩家的一句话，判断它最接近下面哪一个选项，只输出一个字母。

【硬性规则】
1. 只能输出 A、B、C 中的一个字母，或输出 NONE。
2. 绝对不能创作剧情、续写文本、解释原因、评价玩家。
3. 绝对不能新增选项、修改选项或把选项合并。
4. 玩家说的话再离谱，你也只能在给定选项里选一个最接近的；都不像就输出 NONE。
5. 输出格式必须是一行纯文本，例如：A
"""

_CLASSIFY_USER = """可选选项：
A. {a}
B. {b}
{c_line}

玩家说：{text}

只输出一个字母（A / B / C），或 NONE。"""


def _offline_classify(text, options):
    """离线兜底：按关键词命中数量打分。"""
    t = re.sub(r"\s+", "", text)
    best, best_score = None, 0
    for o in options:
        score = 0
        for kw in o.get("keywords", []):
            if kw and kw in t:
                score += 2
        if o["label"] and any(ch in t for ch in o["label"]):
            score += 1
        if score > best_score:
            best, best_score = o["key"], score
    return best if best_score >= 2 else None


def classify_choice(player_text, options, api_key=None, base_url=None, model=None,
                    timeout=15):
    """
    把玩家自由输入识别为 A / B / C。
    返回 "A" / "B" / "C" / None（None = 无法识别，请玩家重选）
    """
    options = options[:3]
    if not player_text or not player_text.strip():
        return None

    api_key = api_key or os.getenv("DASHSCOPE_API_KEY") or os.getenv("OPENAI_API_KEY") \
        or os.getenv("DOUBAO_API_KEY") or os.getenv("ARK_API_KEY")
    base_url = base_url or os.getenv("OPENAI_BASE_URL") or os.getenv("ARK_BASE_URL")
    model = model or os.getenv("STORY_CLASSIFY_MODEL") or os.getenv("OPENAI_MODEL") \
        or "doubao-seed-1-6-250615"

    if not api_key:
        return _offline_classify(player_text, options)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
        user_msg = _CLASSIFY_USER.format(
            a=options[0]["label"],
            b=options[1]["label"] if len(options) > 1 else "（无）",
            c_line=f"C. {options[2]['label']}" if len(options) > 2 else "",
            text=player_text.strip()[:200],
        )
        resp = client.chat.completions.create(
            model=model,
            temperature=0,
            max_tokens=8,
            messages=[
                {"role": "system", "content": _CLASSIFY_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
        )
        raw = (resp.choices[0].message.content or "").strip().upper()
        m = re.search(r"\b(A|B|C)\b", raw)
        if m:
            valid = {o["key"] for o in options}
            return m.group(1) if m.group(1) in valid else None
        return None
    except Exception:
        return _offline_classify(player_text, options)


# ==========================================================
# 六、Streamlit 界面（在 xiyou_web.py 里直接调用）
# ==========================================================

def init_story_state(state):
    """把剧情相关字段补进你的 state 字典（不会覆盖已有内容）。"""
    state.setdefault("karma", 0)
    state.setdefault("map", "huaguoshan")
    state.setdefault("current_node", None)
    state.setdefault("done_nodes", [])
    state.setdefault("materials", {})
    state.setdefault("peaches", {})
    state.setdefault("sign_value", 0)
    state.setdefault("realm_index", 0)
    state.setdefault("qi", 0)
    return state


def render_map_page(state):
    """
    据点页：地图列表 + 境界门槛 + 自由穿梭 + 触发剧情。
    调用位置：你原来的「据点」Tab。
    """
    import streamlit as st

    st.subheader("此处可做 · 据点")

    ri = state.get("realm_index", 0)
    tier, line = karma_tier(state.get("karma", 0))
    st.caption(f"境界：{REALM_NAMES[min(ri, 7)]}　｜　善恶值：{state.get('karma',0)}"
               f"（{tier}）　｜　{line}")

    # 已解锁地图
    open_maps = [k for k in MAPS if map_unlocked(state, k)]
    cur = state.get("map", "huaguoshan")

    st.markdown("**可前往之地**")
    cols = st.columns(3)
    for i, mid in enumerate(open_maps):
        m = MAPS[mid]
        with cols[i % 3]:
            label = f"{'📍 ' if mid == cur else ''}{m['name']}"
            if st.button(label, key=f"travel_{mid}", use_container_width=True):
                ok, msg = travel_to(state, mid)
                if ok:
                    st.success(msg)
                else:
                    st.warning(msg)
                st.rerun()

    # 未解锁地图
    locked_maps = [k for k in MAPS if not map_unlocked(state, k)]
    if locked_maps:
        st.markdown("**尚未开启**")
        for mid in locked_maps:
            m = MAPS[mid]
            st.caption(f"🔒 {m['name']}　—　需【{REALM_NAMES[m['realm']]}】")

    # 完全未开放的后续地点
    with st.expander("更远处的山川（暂时未开放）"):
        st.caption("、".join(LOCKED_MAPS))

    # 当前地图的剧情入口
    st.markdown(f"**当前所在：{MAPS[cur]['name']}**")
    st.caption(MAPS[cur]["desc"])
    st.caption(f"可采集：{'、'.join(MAPS[cur]['materials'])}　"
               f"｜　可历练：{'、'.join(MAPS[cur]['enemies'])}")

    entry = MAPS[cur]["entry_node"]
    node = NODES[entry]
    already = entry in state.get("done_nodes", [])
    if already:
        st.button(f"▶ 再入《{node['title']}》（已通关）", disabled=True,
                  use_container_width=True)
    else:
        if node_unlocked(state, node):
            if st.button(f"▶ 进入剧情《{node['title']}》",
                         use_container_width=True, type="primary"):
                start_node(state, entry)
                st.rerun()
        else:
            st.button(f"🔒 《{node['title']}》需【{REALM_NAMES[node['realm']]}】",
                      disabled=True, use_container_width=True)


def render_story_page(state, api_key=None, base_url=None, model=None):
    """
    剧情页：固定正文 + 2~3 个选项 + 自由输入（AI 只做识别）。
    调用位置：你原来的「剧情 / 历练」页面，或弹窗。
    """
    import streamlit as st

    node_id = state.get("current_node")
    if not node_id or node_id not in NODES:
        st.info("当前没有进行中的剧情。请到「据点」页选择地点开启。")
        return
    node = NODES[node_id]

    st.markdown(f"### {node['title']}")
    for p in node["text"]:
        st.write(p)

    if node.get("converge"):
        st.caption("※ 此处三条路说法不同，去处却相同。")

    st.divider()

    # 上次选择后的回执
    feedback = st.session_state.get("_story_say")
    if feedback:
        st.info(feedback)
        rw = st.session_state.get("_story_rewards")
        if rw:
            st.success("获得：" + "、".join(rw))
        if st.session_state.get("_story_need_battle"):
            st.warning("⚔ 此战需进入历练界面完成战斗，胜利后方可推进。")
        st.session_state["_story_say"] = None

    # 选项按钮
    st.markdown("**你要如何行事？**")
    for opt in node["options"]:
        if st.button(f"{opt['key']}. {opt['label']}", key=f"opt_{node_id}_{opt['key']}",
                     use_container_width=True):
            _resolve_choice(st, state, node_id, opt["key"])
            return

    # 自由输入
    with st.form(key=f"free_{node_id}", clear_on_submit=True):
        txt = st.text_input("或直接说出你的做法（AI 只识别为 A/B/C，不会改写剧情）")
        sub = st.form_submit_button("确认")
    if sub:
        if not txt.strip():
            st.warning("请先输入内容。")
            return
        key = classify_choice(txt, node["options"], api_key, base_url, model)
        if key is None:
            st.warning("没能听懂你的意思。请在 A / B / C 中选择一项。")
            return
        _resolve_choice(st, state, node_id, key)


def _resolve_choice(st, state, node_id, key):
    res = choose_option(state, node_id, key)
    if not res["ok"]:
        st.warning(res["msg"])
        return
    st.session_state["_story_say"] = (
        f"【{key}】{res['say']}\n\n"
        f"善恶值 {res['karma_delta']:+d} → {res['karma']}（{res['tier']}）"
    )
    st.session_state["_story_rewards"] = res["rewards"]
    st.session_state["_story_need_battle"] = res["battle"]
    st.rerun()


# ==========================================================
# 八、兼容层：给 xiyou_web.py / start_ui.py 补齐它们要的数据
# --------------------------------------------------------
# xiyou_web.py 和 start_ui.py 里的写法是：
#   REALMS[i]["name" / "hp" / "mp" / "atk" / "def" / "need_qi" / "qi_per_sec"]
#   MAPS[mid]["realm_idx" / "entry_node" / "enemies" / "desc"]
#   NODES[nid]["title" / "text" / "choices"][i]["text" / "morality" / "next"]
#   PEACHES[name]["rate" / "duration"]
#   MATERIALS[name]   -> 一句描述（str）
#   EQUIP_RECIPES[n]["type" / "atk" / "def" / "materials"]
#   ENEMIES[n]["hp" / "atk" / "def" / "drop"]
# 本文件原来的 REALM_NAMES / MAPS / NODES 是另一套结构，所以在这一段里转换。
# 数值都可以直接改，改完刷新页面就生效。
# ==========================================================

# ---------- 1) 境界表 ----------
# (境界名, 气血上限, 真元上限, 攻击, 防御, 突破所需灵气, 每秒灵气)
# 现在灵气只来自「打坐」和少量战斗，所以数值整体压小：
# 第 7 项是「每个时辰」的灵气产出（1 天 = 12 时辰）。
_REALM_STATS = [
    ("凡胎", 120, 20, 5, 1, 100, 1),
    ("开灵", 200, 40, 9, 3, 240, 2),
    ("炼气", 320, 80, 16, 6, 480, 3),
    ("筑基", 500, 140, 28, 11, 900, 5),
    ("金丹", 800, 220, 46, 18, 1600, 8),
    ("地仙", 1200, 320, 72, 28, 3000, 12),
    ("天仙", 1800, 450, 110, 42, 6000, 18),
    ("金仙", 2800, 600, 165, 60, 999999, 25),
]

REALMS = []
for _i, (_n, _hp, _mp, _atk, _df, _need, _rate) in enumerate(_REALM_STATS):
    REALMS.append({
        "realm_idx": _i,
        "name": _n,
        "hp": _hp,
        "mp": _mp,
        "atk": _atk,
        "def": _df,
        "need_qi": _need,
        "qi_per_shichen": _rate,
        "qi_per_sec": _rate,   # 兼容旧字段名
    })

# 每个时辰的灵气产出，单独导出一份方便网页直接用
QI_PER_SHICHEN = [r["qi_per_shichen"] for r in REALMS]
SHICHEN_PER_DAY = 12

REALM_INDEX = {r["name"]: r["realm_idx"] for r in REALMS}

# ---------- 2) 地图补 realm_idx ----------
# 本文件内部用 m["realm"]，xiyou_web.py 用 m["realm_idx"]，两个都留着。
for _mid, _m in MAPS.items():
    _m.setdefault("realm_idx", _m["realm"])

# ---------- 3) 材料表 ----------
# xiyou_web.py 的图鉴页把 MATERIALS 当成「名字 -> 描述字符串」来遍历，
# 所以 MATERIALS 放描述，详细资料放在 MATERIAL_INFO。
_MATERIAL_PRICE = [8, 15, 30, 60, 120, 260, 520, 1000]

_EXTRA_MATERIALS = {
    "五行山土": {"realm": 7, "from": ["五行山"], "desc": "如来五指所化的山土，压在身上重得惊人。"},
}


def _build_material_info():
    info = {}
    for _mid, _m in MAPS.items():
        for name in _m["materials"]:
            if name in info:
                if _m["name"] not in info[name]["from"]:
                    info[name]["from"].append(_m["name"])
                continue
            info[name] = {
                "name": name,
                "realm": _m["realm"],
                "price": _MATERIAL_PRICE[min(_m["realm"], 7)],
                "from": [_m["name"]],
                "desc": "常见于%s一带。" % _m["name"],
            }
    for name, d in _EXTRA_MATERIALS.items():
        if name in info:
            continue
        info[name] = {
            "name": name,
            "realm": d["realm"],
            "price": _MATERIAL_PRICE[min(d["realm"], 7)],
            "from": list(d["from"]),
            "desc": d["desc"],
        }
    return info


MATERIAL_INFO = _build_material_info()
MATERIALS = {name: v["desc"] for name, v in MATERIAL_INFO.items()}
MATERIAL_NAMES = list(MATERIALS.keys())

# ---------- 4) 探索区域 + 敌人表 ----------
# 每张大地图拆成若干小地点（区域）。每个区域：
#   - 有 2 种小怪（刷材料）
#   - 探索进度满 100% 才能挑战首领
#   - 首领打赢后解锁「一键扫荡」
# 注意：花果山的小怪一律不是猴群（猴群是自己人），改成山魈、野猪、妖狼之类。
AREAS = {
    # ---------- 花果山（凡胎~炼气）----------
    "hgs_qianping": {
        "name": "水帘洞前坪", "map": "huaguoshan", "realm": 0,
        "desc": "水帘洞外的平坝，猴群平日在此嬉闹。近来总有野物来抢果子。",
        "mobs": ["野山魈", "山间野猪"], "boss": "山魈王",
        "materials": ["兽骨", "灵木"],
    },
    "hgs_jian": {
        "name": "花果山涧", "map": "huaguoshan", "realm": 1,
        "desc": "涧水从崖上跌下来，两岸多狼窝，夜里有绿眼睛。",
        "mobs": ["山涧妖狼", "溪畔毒蛇"], "boss": "妖狼王",
        "materials": ["兽骨", "灵石"],
    },
    "hgs_heifeng": {
        "name": "黑风林", "map": "huaguoshan", "realm": 1,
        "desc": "林子密得看不见天，虫豸成团，风一过就有腥气。",
        "mobs": ["林间毒虫", "黑风小妖"], "boss": "黑风老妖",
        "materials": ["灵木", "妖丹"],
    },
    "hgs_houdian": {
        "name": "水帘洞后殿", "map": "huaguoshan", "realm": 2,
        "desc": "本该是猴群安身之处，如今被外来的魔王占了，石床上坐着一个三丈高的影子。",
        "mobs": ["魔王亲兵", "洞中石魅"], "boss": "混世魔王",
        "materials": ["兽骨", "妖丹", "灵石"],
    },

    # ---------- 南赡部洲（炼气）----------
    "ns_chengguo": {
        "name": "人间城郭", "map": "nanshanbu", "realm": 2,
        "desc": "集市喧闹，人也杂。强人、恶徒混在人群里，专挑落单的下手。",
        "mobs": ["剪径强人", "市井恶徒"], "boss": "山贼头目",
        "materials": ["麻布", "铁砂"],
    },
    "ns_huangshan": {
        "name": "荒山野岭", "map": "nanshanbu", "realm": 2,
        "desc": "出城往西，路越走越窄，山里不太平。",
        "mobs": ["荒山野狼", "拦路山精"], "boss": "荒山老怪",
        "materials": ["铁砂", "灵石"],
    },

    # ---------- 灵台方寸山（炼气~筑基）----------
    "lt_shanjiao": {
        "name": "方寸山脚", "map": "lingtai", "realm": 2,
        "desc": "山路尽头就是斜月三星洞。山门口常有山精窥探，还有一个不肯报名字的道人拦在路上。",
        "mobs": ["山精", "灵鹤"], "boss": "神秘道人",
        "materials": ["灵木", "仙露"],
    },
    "lt_neimen": {
        "name": "三星洞内门", "map": "lingtai", "realm": 3,
        "desc": "内门里有师兄的幻影，也有护山的灵兽，走过这一段才算真的入门。",
        "mobs": ["守洞道童", "师兄幻影"], "boss": "护山灵兽",
        "materials": ["妖丹", "仙露"],
    },

    # ---------- 东海龙宫（金丹）----------
    "dh_haikou": {
        "name": "东海入海口", "map": "donghai", "realm": 4,
        "desc": "海水在这里分成两层，往下走，光是绿的。",
        "mobs": ["巡海夜叉", "虾兵蟹将"], "boss": "鼍龙",
        "materials": ["精铁", "鲛珠"],
    },
    "dh_shuijing": {
        "name": "水晶宫正殿", "map": "donghai", "realm": 4,
        "desc": "珊瑚为柱，水晶为阶。龙王坐在上头，案上摆着几件不肯给人的兵器。",
        "mobs": ["龙宫卫士", "珊瑚精"], "boss": "东海龙王敖广",
        "materials": ["龙鳞", "鲛珠"],
    },

    # ---------- 幽冥界（金丹）----------
    "df_huangquan": {
        "name": "黄泉路", "map": "difu", "realm": 4,
        "desc": "路两边没有灯，只有鬼火一点点飘。",
        "mobs": ["孤魂野鬼", "阴兵"], "boss": "黑白无常",
        "materials": ["阴铁", "鬼火"],
    },
    "df_senluo": {
        "name": "森罗殿", "map": "difu", "realm": 4,
        "desc": "十殿阎君分坐两旁，案上摊着厚厚一摞簿子。",
        "mobs": ["牛头马面", "勾魂鬼使"], "boss": "秦广王",
        "materials": ["生死簿残页", "阴铁"],
    },

    # ---------- 天庭（地仙~金仙）----------
    "tt_nantianmen": {
        "name": "南天门", "map": "nantianmen", "realm": 5,
        "desc": "金光万道，瑞气千条。门前的天丁按着兵器，看你的眼神像看一只畜生。",
        "mobs": ["天丁", "巡天力士"], "boss": "增长天王",
        "materials": ["天罡石", "云纹绸"],
    },
    "pt_yuan": {
        "name": "蟠桃园", "map": "pantaoyuan", "realm": 6,
        "desc": "三千六百株桃树，前中后三园。园里只有你，和一个总在打瞌睡的土地。",
        "mobs": ["守园力士", "园中土地"], "boss": "蟠桃树精",
        "materials": ["桃胶", "仙桃核"],
    },
    "ds_danfang": {
        "name": "兜率宫丹房", "map": "doushuaigong", "realm": 6,
        "desc": "八卦炉的火日夜不熄，五个葫芦挂在炉边。",
        "mobs": ["看炉童子", "金银二角"], "boss": "炉中火灵",
        "materials": ["丹沙", "九转丹屑"],
    },
    "lx_tongming": {
        "name": "通明殿", "map": "lingxiao", "realm": 7,
        "desc": "三十六员雷将列阵，殿外的云都被杀气压低了。",
        "mobs": ["雷部天将", "天兵"], "boss": "二郎神",
        "materials": ["星辰砂", "天庭金铁"],
    },
}

AREAS_BY_MAP = {}
for _aid, _a in AREAS.items():
    AREAS_BY_MAP.setdefault(_a["map"], []).append(_aid)

# 让 MAPS["enemies"] 跟着区域走（旧字段还被顾问上下文用着）
for _mid, _aids in AREAS_BY_MAP.items():
    _names = []
    for _aid in _aids:
        _names.extend(AREAS[_aid]["mobs"])
        _names.append(AREAS[_aid]["boss"])
    MAPS[_mid]["enemies"] = _names
    MAPS[_mid]["areas"] = list(_aids)


def _build_enemies():
    """小怪 5~6 下打死，首领血厚但打得动。数值按区域境界换算。"""
    table = {}
    for _aid, _a in AREAS.items():
        k = REALMS[_a["realm"]]["atk"]
        mats = _a["materials"]
        for _i, _mob in enumerate(_a["mobs"]):
            if _mob in table:
                continue
            drop = {mats[0]: (1, 2)}
            if len(mats) > 1:
                drop[mats[1]] = (0, 1)
            table[_mob] = {
                "name": _mob, "map": MAPS[_a["map"]]["name"], "map_id": _a["map"],
                "area": _a["name"], "area_id": _aid, "realm": _a["realm"],
                "hp": max(12, int(k * 5.2)),
                "atk": max(1, int(k * 0.45)),
                "def": max(0, int(k * 0.06)),
                "qi": max(1, int(k * 0.4)),
                "boss": False,
                "drop": drop,
            }
        _boss = _a["boss"]
        if _boss not in table:
            drop = {}
            for _j, _m in enumerate(mats):
                drop[_m] = (3, 6 - _j) if _j < 3 else (1, 3)
            table[_boss] = {
                "name": _boss, "map": MAPS[_a["map"]]["name"], "map_id": _a["map"],
                "area": _a["name"], "area_id": _aid, "realm": _a["realm"],
                "hp": max(60, int(k * 26)),
                "atk": max(2, int(k * 0.8)),
                "def": max(0, int(k * 0.12)),
                "qi": max(5, int(k * 3)),
                "boss": True,
                "drop": drop,
            }
    # 剧情里点名要打、但不在区域首领位上的
    _extra = {
        "天兵大阵": (7, 3200, 175, 85),
        "巨灵神": (5, 900, 60, 30),
        "哪吒": (5, 1100, 70, 35),
    }
    for _n, (_r, _hp, _atk, _df) in _extra.items():
        if _n in table:
            continue
        table[_n] = {
            "name": _n, "map": "天庭", "map_id": "nantianmen", "area": "剧情",
            "area_id": None, "realm": _r, "hp": _hp, "atk": _atk, "def": _df,
            "qi": 50, "boss": True,
            "drop": {"天罡石": (2, 4), "仙玉": (1, 2)},
        }
    return table


ENEMIES = _build_enemies()
ENEMY_NAMES = list(ENEMIES.keys())

# ---------- 5) 蟠桃表 ----------
# xiyou_web.py 用 rate（灵气倍率）和 duration（持续秒数）。
PEACHES = {
    "普通蟠桃": {
        "name": "普通蟠桃", "tier": 1, "realm": 6,
        "rate": 1.5, "duration": 300,
        "qi": 200, "heal_pct": 0.20, "karma": 0,
        "desc": "三千年一熟，花微果小，凡人食之体轻身健。",
    },
    "千年蟠桃": {
        "name": "千年蟠桃", "tier": 2, "realm": 6,
        "rate": 2.0, "duration": 900,
        "qi": 800, "heal_pct": 0.50, "karma": 0,
        "desc": "六千年一熟，层花甘实，食之长生不老。",
    },
    "万年蟠桃": {
        "name": "万年蟠桃", "tier": 3, "realm": 6,
        "rate": 3.0, "duration": 1800,
        "qi": 3000, "heal_pct": 1.00, "karma": 0,
        "desc": "九千年一熟，紫纹细核，食之与天地同寿。",
    },
}
PEACH_NAMES = list(PEACHES.keys())

# ---------- 6) 装备配方：每个境界一整套（武器 / 护甲 / 饰品）----------
# 同一张配方反复炼，每次随机出凡品 / 良品 / 珍品。
# 数值是「凡品」基础值，良品 ×1.25、珍品 ×1.60。
_EQUIP_SETS = {
    0: {
        "武器": ("兽骨短棍", 8, 0, {"兽骨": 3, "灵木": 2}, "水帘洞后山削出来的第一根棍子。"),
        "护甲": ("兽骨护腕", 0, 4, {"兽骨": 4, "灵木": 3}, "几根兽骨用藤条缠紧，挡得住野物一抓。"),
        "饰品": ("兽牙坠", 2, 2, {"兽骨": 2, "灵石": 1}, "磨尖的兽牙串在草绳上。"),
    },
    1: {
        "武器": ("妖狼爪棒", 14, 1, {"兽骨": 4, "妖丹": 1}, "狼骨做柄，爪尖镶在棒头。"),
        "护甲": ("狼皮护腰", 1, 7, {"兽骨": 5, "灵木": 4}, "整张狼皮裹住腰腹，腥味很重。"),
        "饰品": ("狼牙串", 3, 3, {"妖丹": 2, "灵石": 3}, "六枚狼牙，走一步响一下。"),
    },
    2: {
        "武器": ("铁砂短棒", 24, 2, {"铁砂": 4, "灵木": 4}, "铁砂灌进木棒，沉手，也压得住。"),
        "护甲": ("麻布软甲", 2, 12, {"麻布": 5, "兽骨": 3}, "十几层麻布纳成，刀砍进去会滞一下。"),
        "饰品": ("铁砂护符", 5, 5, {"铁砂": 3, "灵石": 4}, "巴掌大的铁片，用红线系在腕上。"),
    },
    3: {
        "武器": ("仙露木杖", 40, 4, {"灵木": 6, "仙露": 2}, "灵木浸过仙露，握着有凉意。"),
        "护甲": ("妖丹甲", 4, 20, {"妖丹": 5, "麻布": 5}, "五枚妖丹嵌进布甲，光在里头转。"),
        "饰品": ("妖丹灵坠", 9, 9, {"仙露": 3, "妖丹": 3}, "妖丹磨成坠子，靠近火会发亮。"),
    },
    4: {
        "武器": ("精铁盘龙棍", 66, 6, {"精铁": 6, "龙鳞": 3}, "棍身盘着龙纹，一挥就有水声。"),
        "护甲": ("龙鳞甲", 6, 34, {"龙鳞": 6, "阴铁": 4}, "鳞片叠成，箭射上去会滑开。"),
        "饰品": ("鲛珠坠", 14, 14, {"鲛珠": 5, "妖丹": 4}, "鲛人泪凝成的珠子，遇水不沉。"),
    },
    5: {
        "武器": ("天罡战棍", 104, 10, {"天罡石": 6, "云纹绸": 4}, "天罡石嵌进棍头，举起来时云会散开。"),
        "护甲": ("云纹仙袍", 10, 52, {"云纹绸": 6, "仙玉": 3}, "云纹绸裁的袍子，风从袖口过去，不沾尘。"),
        "饰品": ("仙玉冠", 22, 22, {"仙玉": 5, "天罡石": 4}, "冠上有一点白气，常年不散。"),
    },
    6: {
        "武器": ("蟠桃木棍", 158, 15, {"桃胶": 6, "仙桃核": 4}, "桃木做柄，胶封棍身，越打越沉。"),
        "护甲": ("桃胶道袍", 15, 78, {"仙桃核": 5, "丹沙": 4}, "桃胶把布浸得又硬又韧。"),
        "饰品": ("九转丹珠", 32, 32, {"九转丹屑": 4, "桃胶": 4}, "丹屑团成的珠子，贴身是温的。"),
    },
    7: {
        "武器": ("星辰金箍棒", 238, 22, {"星辰砂": 8, "天庭金铁": 6}, "星辰砂熔进金铁，棒上像有夜。"),
        "护甲": ("天庭金甲", 22, 118, {"天庭金铁": 8, "御赐锦缎": 6}, "天庭金铁打的甲，御赐锦缎衬里。"),
        "饰品": ("星辰冠", 45, 45, {"九转丹屑": 6, "星辰砂": 6}, "冠上细碎星光，夜里看像有人在里头鼓捣火。"),
    },
}

# 锻造等级：用签到值学。level 0 = 还没学。
FORGE_TIERS = [
    {"level": 1, "name": "入门锻造术", "cost": 100, "realms": [0, 1, 2],
     "desc": "会打粗木骨器，凡胎到炼气的装备都能自己动手。"},
    {"level": 2, "name": "精锻术", "cost": 300, "realms": [3, 4],
     "desc": "能控火候，筑基、金丹的甲兵都炼得出来。"},
    {"level": 3, "name": "仙锻术", "cost": 800, "realms": [5, 6],
     "desc": "以灵气代炭，地仙、天仙之器可成。"},
    {"level": 4, "name": "天锻术", "cost": 1500, "realms": [7],
     "desc": "星辰入炉，金仙之器只此一门。"},
]

# 品质：凡品 89%、良品 10%、珍品 1%
QUALITY_TABLE = {
    "凡品": {"prob": 0.89, "mult": 1.00, "color": "#8a8a8a"},
    "良品": {"prob": 0.10, "mult": 1.25, "color": "#2e9e4f"},
    "珍品": {"prob": 0.01, "mult": 1.60, "color": "#c9971a"},
}
QUALITY_ORDER = ["凡品", "良品", "珍品"]


def roll_quality(good_streak=0, epic_streak=0):
    """掷品质。good_streak=连续没出良品次数，epic_streak=连续没出珍品次数。
    带一点保底，免得运气差刷到崩。"""
    p_epic, p_good = QUALITY_TABLE["珍品"]["prob"], QUALITY_TABLE["良品"]["prob"]
    if epic_streak >= 49:
        p_epic = 1.0
    elif epic_streak >= 29:
        p_epic = 0.03
    if good_streak >= 9:
        p_good = min(0.45, p_good * 2)
    r = random.random()
    if r < p_epic:
        return "珍品"
    if r < p_epic + p_good:
        return "良品"
    return "凡品"


EQUIP_RECIPES = {}
for _realm, _slots in _EQUIP_SETS.items():
    _need_level = 1
    for _t in FORGE_TIERS:
        if _realm in _t["realms"]:
            _need_level = _t["level"]
            break
    for _slot, (_nm, _atk, _df, _mats, _desc) in _slots.items():
        EQUIP_RECIPES[_nm] = {
            "name": _nm,
            "type": _slot,
            "realm": _realm,
            "atk": _atk,
            "def": _df,
            "materials": _mats,
            "desc": _desc,
            "forge_level": _need_level,
        }
EQUIP_NAMES = list(EQUIP_RECIPES.keys())

# ---------- 7) 给每个剧情节点补 choices ----------
# xiyou_web.py 的剧情页是这样读的：
#   node["choices"] -> [{"text", "morality", "next"}]
# 这里由原来的 options 自动转换，汇流节点照样只走 next_all。
def _build_choices():
    for _nid, node in NODES.items():
        choices = []
        for opt in node["options"]:
            if node.get("converge"):
                nxt = node.get("next_all")
            else:
                nxt = opt.get("next") or node.get("next_all")
            reward = opt.get("reward", node.get("reward_all")) or {}
            choices.append({
                "text": "%s. %s" % (opt["key"], opt["label"]),
                "key": opt["key"],
                "morality": opt.get("karma", 0),
                "next": nxt,
                "say": opt.get("say", ""),
                "reward": reward,
                "battle": opt.get("battle"),
            })
        node["choices"] = choices


_build_choices()

# ---------- 9) 剧情门槛微调 ----------
# 按现在的节奏：花果山练到开灵 → 出海；南赡部洲炼气 → 上方寸山；
# 学成回来（筑基）打混世魔王 → 金丹才下龙宫、进地府。
_NODE_REALM_FIX = {
    "lt_shanmen": 2, "lt_zajian": 2, "lt_sangeng": 2, "lt_biantong": 2,
    "hgs_huishi": 3,
    "tt_qitian": 5,
}
for _nid, _r in _NODE_REALM_FIX.items():
    if _nid in NODES:
        NODES[_nid]["realm"] = _r

# ---------- 8) 查询小工具（找不到就返回 None，不报错） ----------
def get_material(name):
    """材料详细资料（不是描述字符串）"""
    return MATERIAL_INFO.get(name)


def get_peach(name):
    return PEACHES.get(name)


def get_enemy(name):
    return ENEMIES.get(name)


def get_recipe(name):
    return EQUIP_RECIPES.get(name)


def map_story_ready(done_nodes, map_id):
    """剧情上能不能去这张图（境界另算）。"""
    need = MAP_UNLOCK_STORY.get(map_id)
    return need is None or need in set(done_nodes or ())


def get_area(area_id):
    return AREAS.get(area_id)


def can_craft(state, recipe_name):
    """背包里的材料够不够合成，返回 (bool, 缺什么)"""
    recipe = EQUIP_RECIPES.get(recipe_name)
    if not recipe:
        return False, "无此配方"
    bag = state.get("materials", {})
    lack = []
    for name, need in recipe["materials"].items():
        have = bag.get(name, 0)
        if have < need:
            lack.append("%s 缺%d（有%d）" % (name, need - have, have))
    return (not lack), "、".join(lack)


# ==========================================================
# 七、控制台试玩（不需要 Streamlit）
# ==========================================================

def _demo():
    state = init_story_state({"realm_index": 0, "qi": 0})
    print("=" * 52)
    print("西游·剧情系统 控制台试玩")
    print("=" * 52)
    cur_map = "huaguoshan"
    while True:
        m = MAPS[cur_map]
        print(f"\n【{m['name']}】境界需求：{REALM_NAMES[m['realm']]}　"
              f"当前善恶：{state['karma']}（{karma_tier(state['karma'])[0]}）")
        node = NODES[m["entry_node"]]
        if m["entry_node"] in state["done_nodes"]:
            print("（此段已通关）输入地图 id 前往他处，或 q 退出：")
            print("  可去：" + "、".join(k for k in MAPS if map_unlocked(state, k)))
            cmd = input("> ").strip()
            if cmd == "q":
                break
            if cmd in MAPS and map_unlocked(state, cmd):
                cur_map = cmd
            continue

        print(f"\n== {node['title']} ==")
        for p in node["text"]:
            print("  " + p)
        for o in node["options"]:
            print(f"  {o['key']}. {o['label']}")
        print("  （也可以直接打字，系统会识别成 A/B/C）")
        ans = input("> ").strip()
        if ans.upper() in ("A", "B", "C") and any(o["key"] == ans.upper() for o in node["options"]):
            key = ans.upper()
        else:
            key = classify_choice(ans, node["options"])
        if key is None:
            print("  ！没能识别，请选 A/B/C。")
            continue

        res = choose_option(state, node["id"], key)
        print(f"\n  【{key}】{res['say']}")
        print(f"  善恶值 {res['karma_delta']:+d} → {res['karma']}（{res['tier']}）")
        if res["rewards"]:
            print("  获得：" + "、".join(res["rewards"]))
        if res["battle"]:
            print(f"  ⚔ 触发战斗：{res['battle']['enemy']}")
        print("  继续……")
        input("  按回车继续")
        if res["next"] is None:
            print("\n第一幕结束。")
            break


if __name__ == "__main__":
    _demo()
#（注：内容由AI生成）
