STATUS_ITEMS = [
    ("wishlist", "想投"),
    ("applied", "已投递"),
    ("contacted", "已沟通"),
    ("written", "笔试"),
    ("interview_1", "一面"),
    ("interview_2", "二面"),
    ("interview_final", "终面"),
    ("offer", "Offer"),
    ("accepted", "已接受"),
    ("rejected", "已拒绝"),
    ("closed", "已关闭"),
]

STATUS_LABELS = {k: v for k, v in STATUS_ITEMS}
STATUS_ORDER = [k for k, _ in STATUS_ITEMS]

SOURCES = ["BOSS直聘", "智联招聘", "前程无忧", "拉勾", "猎聘", "官网", "内推", "海投网", "其他"]
JOB_TYPES = ["全职", "实习", "兼职", "校招", "社招"]

FUNNEL_STAGES = [
    ("applied", "投递"),
    ("contacted", "沟通"),
    ("interview", "面试"),
    ("offer", "Offer"),
]

INTERVIEW_STATUSES = {"written", "interview_1", "interview_2", "interview_final"}
ACTIVE_STATUSES = {
    "wishlist",
    "applied",
    "contacted",
    "written",
    "interview_1",
    "interview_2",
    "interview_final",
}

COMMON_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "Go", "C++", "C#", "Rust", "PHP", "Kotlin",
    "React", "Vue", "Angular", "Next.js", "Node.js", "Spring", "Django", "FastAPI", "Flask",
    "MySQL", "PostgreSQL", "Redis", "MongoDB", "Elasticsearch", "Kafka", "RabbitMQ",
    "Docker", "Kubernetes", "Linux", "Git", "Nginx", "CI/CD",
    "机器学习", "深度学习", "NLP", "PyTorch", "TensorFlow", "数据分析", "Pandas", "SQL",
    "算法", "数据结构", "微服务", "Linux运维", "测试", "产品", "UI", "UX",
    "HTML", "CSS", "Webpack", "Vite", "Tailwind", "Ant Design",
    "AWS", "Azure", "GCP", "Hive", "Spark", "Flink",
]

CITIES = [
    "北京", "上海", "广州", "深圳", "杭州", "成都", "南京", "武汉", "西安", "苏州",
    "长沙", "重庆", "天津", "郑州", "合肥", "厦门", "青岛", "大连", "远程",
]
