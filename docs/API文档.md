# Bili-PY API文档

## 服务器信息

| 项目 | 值 |
|------|-----|
| 服务地址 | http://127.0.0.1:5000 |
| 前端入口 | http://127.0.0.1:5000/static/login.html |
| 数据库 | MySQL (py_tv) |
| 认证方式 | 用户名/密码登录 |

---

## 📚 通用约定

### 请求格式

所有API均支持GET请求，参数在URL查询字符串中传递。

```
GET /endpoint?param1=value1&param2=value2
```

### 响应格式

**成功响应** (HTTP 200):
```json
{
    "code": 0,
    "msg": "success",
    "data": {}
}
```

**错误响应**:
```json
{
    "code": -1,
    "msg": "error message",
    "data": null
}
```

### 状态码

| 代码 | 含义 | 说明 |
|------|------|------|
| 0 | 成功 | 请求成功 |
| -1 | 失败 | 请求失败 |

---

## 🔐 认证相关

### 1. 用户登录

```
GET /login
```

**参数**:

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| username | string | 是 | 用户名 |
| password | string | 是 | 密码 |

**请求示例**:
```
GET /login?username=admin&password=admin123
```

**成功响应**:
```
success
```

**错误响应**:
```
账号或密码错误
```

**cURL示例**:
```bash
curl "http://127.0.0.1:5000/login?username=admin&password=admin123"
```

**JavaScript示例**:
```javascript
fetch('http://127.0.0.1:5000/login?username=admin&password=admin123')
    .then(response => response.text())
    .then(data => {
        if (data === 'success') {
            window.location.href = 'views/index2.html';
        } else {
            alert(data);
        }
    });
```

---

### 2. 用户注册

```
GET /register
```

**参数**:

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| username | string | 是 | 用户名（唯一） |
| password1 | string | 是 | 密码 |
| password2 | string | 是 | 确认密码（必须与password1相同） |

**请求示例**:
```
GET /register?username=newuser&password1=123456&password2=123456
```

**成功响应**:
```
success
```

**错误响应**:
```
两次密码不一致
```

或

```
用户名已存在
```

**JavaScript示例**:
```javascript
document.getElementById('register').addEventListener('click', function() {
    const username = document.getElementById('username').value;
    const password1 = document.getElementById('password1').value;
    const password2 = document.getElementById('password2').value;
    
    fetch(`/register?username=${username}&password1=${password1}&password2=${password2}`)
        .then(response => response.text())
        .then(data => {
            if (data === 'success') {
                alert('注册成功');
                window.location.href = 'login.html';
            } else {
                alert(data);
            }
        });
});
```

---

## 📺 电视剧数据相关

### 3. 获取电视剧列表

```
GET /tv
```

**参数**:

| 参数 | 类型 | 必需 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| per_page | int | 否 | 10 | 每页数量 |
| title | string | 否 | 空 | 搜索标题关键词 |

**请求示例**:
```
GET /tv
GET /tv?page=2&per_page=20
GET /tv?title=进击&per_page=15
```

**响应**:
```json
{
    "tvs": [
        {
            "id": "128546",
            "media_id": 7255308,
            "title": "进击的巨人 The Final Season",
            "actor": "梶裕貴\n岡本信彦\n松本梨香",
            "tags": "热血,冒险,奇幻",
            "orders": 1,
            "created": "2024-01-15 10:30:00",
            "updated": "2024-01-15 10:30:00",
            "number": "8500万次播放",
            "rate_count": 123456,
            "rate_source": 9.2
        }
    ],
    "total": 26640,
    "pages": 2664,
    "page": 1,
    "per_page": 10
}
```

**JavaScript示例**:
```javascript
async function getTVList(page = 1, perPage = 10, title = '') {
    const params = new URLSearchParams({
        page: page,
        per_page: perPage,
        title: title
    });
    
    const response = await fetch(`/tv?${params}`);
    const data = await response.json();
    
    console.log(`总共${data.total}部电视剧，第${data.page}/${data.pages}页`);
    data.tvs.forEach(tv => {
        console.log(`${tv.title} - ${tv.rate_source}分 - ${tv.number}`);
    });
}

// 使用示例
getTVList(1, 20, '进击');
```

---

## 📊 数据统计相关

### 4. 获取播放量排行

```
GET /zip/tvList
```

**参数**: 无

**请求示例**:
```
GET /zip/tvList
```

**响应**:
```json
{
    "data": [
        {
            "id": "128546",
            "title": "进击的巨人 The Final Season",
            "number": "8500万次播放",
            "order": 1
        },
        {
            "id": "128547",
            "title": "刀剑神域",
            "number": "7200万次播放",
            "order": 2
        }
    ],
    "code": 0,
    "msg": "success"
}
```

**说明**: 返回播放量排行前50的电视剧

---

### 5. 获取标签统计

```
GET /zip/tvTags
```

**参数**: 无

**请求示例**:
```
GET /zip/tvTags
```

**响应**:
```json
{
    "all": 5234,
    "max": 456,
    "pipData": {
        "悬疑": 456,
        "恋爱": 423,
        "动作": 398,
        "奇幻": 345,
        "科幻": 312,
        "冒险": 289,
        "日常": 234,
        "治愈": 198,
        "校园": 156,
        "青春": 143,
        "其他": 1280
    },
    "chartTitle": ["悬疑", "恋爱", "动作", "奇幻", "科幻", ...],
    "chartsData": [456, 423, 398, 345, 312, ...]
}
```

**参数说明**:
- `all`: 标签总数
- `max`: 单个标签最大出现次数
- `pipData`: 用于绘制饼图的数据
- `chartTitle`: 标签名列表（按数量倒序，前10个+其他）
- `chartsData`: 对应的数量列表

---

### 6. 获取演员排行

```
GET /zip/tvActor
```

**参数**: 无

**请求示例**:
```
GET /zip/tvActor
```

**响应**:
```json
{
    "title": ["梶裕貴", "岡本信彦", "松本梨香", "杉田智和", "石川界人"],
    "number": [45, 38, 35, 32, 28]
}
```

**说明**: 返回出演作品最多的演员TOP10

---

### 7. 获取地区分布

```
GET /zip/tvArea
```

**参数**: 无

**请求示例**:
```
GET /zip/tvArea
```

**响应**:
```json
{
    "title": ["日本", "中国", "美国", "韩国", "欧洲"],
    "number": [8500, 3200, 1500, 800, 640]
}
```

**说明**: 返回各地区的作品数统计

---

### 8. 获取评分排行

```
GET /zip/tvRate
```

**参数**: 无

**请求示例**:
```
GET /zip/tvRate
```

**响应**:
```json
{
    "title": ["进击的巨人 The Final Season", "死亡笔记", "钢之炼金术师", "代码极客"],
    "number": [9.2, 9.1, 9.0, 8.9]
}
```

**说明**: 返回评分最高的电视剧TOP10

---

## 🔮 预测相关

### 9. 预测评分

```
GET /zip/yuce
```

**参数**:

| 参数 | 类型 | 必需 | 说明 | 示例 |
|------|------|------|------|------|
| number | int | 是 | 播放量（单位：万次） | 800 (表示800万次) |
| rate_count | int | 是 | 评分人数 | 120 |

**请求示例**:
```
GET /zip/yuce?number=800&rate_count=120
GET /zip/yuce?number=5000&rate_count=500
```

**响应**:
```json
{
    "data": 8.23,
    "code": 0,
    "msg": "success"
}
```

**说明**: 
- 基于线性回归模型，根据播放量和评分人数预测电视剧的评分
- 返回的data字段即为预测分数
- 预测模型使用数据库中的全部历史数据训练
- 训练集与测试集比例为7:3

**JavaScript示例**:
```javascript
async function predictScore(playCount, rateCount) {
    const response = await fetch(`/zip/yuce?number=${playCount}&rate_count=${rateCount}`);
    const result = await response.json();
    
    if (result.code === 0) {
        console.log(`预测评分: ${result.data.toFixed(1)}/10`);
        return result.data;
    } else {
        console.error('预测失败:', result.msg);
        return null;
    }
}

// 使用示例
predictScore(800, 120).then(score => {
    document.getElementById('prediction').textContent = `预测评分: ${score.toFixed(1)}分`;
});
```

**模型说明**:
```python
# 模型训练过程
features = [播放量, 评分人数]
target = [实际评分]

model = LinearRegression()
model.fit(X_train, y_train)

# 预测
predicted_score = model.predict([[800, 120]])[0]  # 输出：8.23
```

---

## 🔗 跨域资源共享 (CORS)

所有API都启用了CORS，支持来自任何源的跨域请求。

```javascript
// 跨域请求示例
fetch('http://127.0.0.1:5000/zip/tvList', {
    method: 'GET',
    headers: {
        'Content-Type': 'application/json'
    }
})
.then(response => response.json())
.then(data => console.log(data));
```

---

## 📋 完整API速查表

| 功能 | 方法 | 路由 | 参数 |
|------|------|------|------|
| 登录 | GET | `/login` | username, password |
| 注册 | GET | `/register` | username, password1, password2 |
| 电视剧列表 | GET | `/tv` | page, per_page, title |
| 播放量排行 | GET | `/zip/tvList` | - |
| 标签统计 | GET | `/zip/tvTags` | - |
| 演员排行 | GET | `/zip/tvActor` | - |
| 地区分布 | GET | `/zip/tvArea` | - |
| 评分排行 | GET | `/zip/tvRate` | - |
| 预测评分 | GET | `/zip/yuce` | number, rate_count |

---

## 🔌 集成示例

### 完整的前端页面集成

```html
<!DOCTYPE html>
<html>
<head>
    <title>Bili-PY API 测试</title>
    <style>
        body { font-family: Arial; max-width: 1200px; margin: 0 auto; }
        .section { margin: 20px 0; padding: 15px; border: 1px solid #ccc; }
        .section h2 { margin-top: 0; }
        input, button { padding: 8px; margin: 5px; }
        button { background: #4CAF50; color: white; border: none; cursor: pointer; }
        button:hover { background: #45a049; }
        .result { background: #f5f5f5; padding: 10px; margin-top: 10px; }
    </style>
</head>
<body>

<h1>Bili-PY API 测试工具</h1>

<!-- 登录模块 -->
<div class="section">
    <h2>1. 用户登录</h2>
    <input type="text" id="username" placeholder="用户名" value="admin">
    <input type="password" id="password" placeholder="密码" value="admin123">
    <button onclick="login()">登录</button>
    <div class="result" id="loginResult"></div>
</div>

<!-- 电视剧查询模块 -->
<div class="section">
    <h2>2. 查询电视剧</h2>
    <input type="text" id="title" placeholder="搜索标题" value="进击">
    <input type="number" id="page" placeholder="页码" value="1">
    <button onclick="searchTV()">搜索</button>
    <div class="result" id="tvResult"></div>
</div>

<!-- 数据统计模块 -->
<div class="section">
    <h2>3. 数据统计</h2>
    <button onclick="getTVList()">播放量排行</button>
    <button onclick="getTags()">标签统计</button>
    <button onclick="getActors()">演员排行</button>
    <button onclick="getAreas()">地区分布</button>
    <button onclick="getRatings()">评分排行</button>
    <div class="result" id="statsResult"></div>
</div>

<!-- 预测模块 -->
<div class="section">
    <h2>4. 评分预测</h2>
    <input type="number" id="playCount" placeholder="播放量(万次)" value="800">
    <input type="number" id="rateCount" placeholder="评分人数" value="120">
    <button onclick="predict()">预测</button>
    <div class="result" id="predictResult"></div>
</div>

<script>
const API_BASE = 'http://127.0.0.1:5000';

async function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    const response = await fetch(`${API_BASE}/login?username=${username}&password=${password}`);
    const data = await response.text();
    
    document.getElementById('loginResult').textContent = 
        data === 'success' ? '✅ 登录成功' : '❌ ' + data;
}

async function searchTV() {
    const title = document.getElementById('title').value;
    const page = document.getElementById('page').value;
    
    const response = await fetch(`${API_BASE}/tv?title=${title}&page=${page}&per_page=5`);
    const data = await response.json();
    
    let html = `<p>找到 ${data.total} 部电视剧，第 ${data.page}/${data.pages} 页</p>`;
    html += '<table border="1"><tr><th>标题</th><th>演员</th><th>评分</th><th>播放量</th></tr>';
    data.tvs.forEach(tv => {
        html += `<tr><td>${tv.title}</td><td>${tv.actor.split('\n')[0]}</td><td>${tv.rate_source}</td><td>${tv.number}</td></tr>`;
    });
    html += '</table>';
    
    document.getElementById('tvResult').innerHTML = html;
}

async function getTVList() {
    const response = await fetch(`${API_BASE}/zip/tvList`);
    const result = await response.json();
    
    let html = '<h3>播放量排行</h3><ol>';
    result.data.slice(0, 10).forEach(tv => {
        html += `<li>${tv.title} - ${tv.number}</li>`;
    });
    html += '</ol>';
    
    document.getElementById('statsResult').innerHTML = html;
}

async function getTags() {
    const response = await fetch(`${API_BASE}/zip/tvTags`);
    const result = await response.json();
    
    let html = '<h3>标签分布</h3><p>' + JSON.stringify(result.pipData).replace(/,/g, '<br>') + '</p>';
    
    document.getElementById('statsResult').innerHTML = html;
}

async function getActors() {
    const response = await fetch(`${API_BASE}/zip/tvActor`);
    const result = await response.json();
    
    let html = '<h3>演员排行</h3><ol>';
    for (let i = 0; i < result.title.length; i++) {
        html += `<li>${result.title[i]} - ${result.number[i]}部作品</li>`;
    }
    html += '</ol>';
    
    document.getElementById('statsResult').innerHTML = html;
}

async function getAreas() {
    const response = await fetch(`${API_BASE}/zip/tvArea`);
    const result = await response.json();
    
    let html = '<h3>地区分布</h3><ol>';
    for (let i = 0; i < result.title.length; i++) {
        html += `<li>${result.title[i]} - ${result.number[i]}部</li>`;
    }
    html += '</ol>';
    
    document.getElementById('statsResult').innerHTML = html;
}

async function getRatings() {
    const response = await fetch(`${API_BASE}/zip/tvRate`);
    const result = await response.json();
    
    let html = '<h3>评分排行</h3><ol>';
    for (let i = 0; i < result.title.length; i++) {
        html += `<li>${result.title[i]} - ${result.number[i]}分</li>`;
    }
    html += '</ol>';
    
    document.getElementById('statsResult').innerHTML = html;
}

async function predict() {
    const playCount = document.getElementById('playCount').value;
    const rateCount = document.getElementById('rateCount').value;
    
    const response = await fetch(`${API_BASE}/zip/yuce?number=${playCount}&rate_count=${rateCount}`);
    const result = await response.json();
    
    if (result.code === 0) {
        document.getElementById('predictResult').innerHTML = 
            `<h3>预测结果</h3><p>播放量: ${playCount}万次 | 评分人数: ${rateCount}</p><p><strong>预测评分: ${result.data.toFixed(2)}/10</strong></p>`;
    } else {
        document.getElementById('predictResult').innerHTML = '❌ 预测失败: ' + result.msg;
    }
}
</script>

</body>
</html>
```

将上面的HTML保存为 `api_test.html`，在浏览器中打开即可测试所有API。

---

## 🚀 性能建议

1. **使用缓存**: 对于不常变化的数据（如标签、演员），可在前端缓存
2. **分页查询**: 获取列表数据时使用分页，避免一次加载过多数据
3. **批量请求**: 如果需要多个统计数据，可并行发送多个请求
4. **错误处理**: 始终检查响应的code字段，妥善处理错误情况

---

## 📞 技术支持

如有问题，请查看：
1. 项目根目录的 `项目分析报告.md` - 详细的项目说明
2. 项目根目录的 `快速部署指南.md` - 部署和启动步骤
3. 源代码注释 - 代码级的说明

---

**最后更新**: 2025年11月21日
