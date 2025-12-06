# Mac 本机安装 Hive 完整指南

## 📋 概述

根据项目分析报告，当前系统使用 **MySQL** 替代了设计目标中的 **Hive 数据仓库**。如果要在 Mac 本机上部署 Hive 以符合原始设计目标，需要安装以下软件栈。

---

## 🔧 必需软件清单

### 1. **Java JDK** (必需)
- **版本要求**: JDK 8 或 JDK 11（推荐 JDK 8）
- **用途**: Hive 和 Hadoop 都基于 Java 运行
- **安装方式**:
  ```bash
  # 使用 Homebrew 安装
  brew install openjdk@8
  
  # 或安装 OpenJDK 11
  brew install openjdk@11
  
  # 配置环境变量（添加到 ~/.zshrc 或 ~/.bash_profile）
  export JAVA_HOME=$(/usr/libexec/java_home -v 8)
  export PATH=$JAVA_HOME/bin:$PATH
  ```

### 2. **Hadoop** (必需)
- **版本要求**: Hadoop 3.x（推荐 3.3.x）
- **用途**: Hive 运行在 Hadoop 之上，依赖 HDFS 存储数据
- **安装方式**:
  ```bash
  # 使用 Homebrew 安装
  brew install hadoop
  
  # 或手动下载安装
  # 下载地址: https://hadoop.apache.org/releases.html
  # 解压到 /usr/local/hadoop
  ```

### 3. **Hive** (必需)
- **版本要求**: Hive 3.x（推荐 3.1.3）
- **用途**: 数据仓库系统，提供 SQL 查询能力
- **安装方式**:
  ```bash
  # 使用 Homebrew 安装
  brew install hive
  
  # 或手动下载安装
  # 下载地址: https://hive.apache.org/downloads.html
  # 解压到 /usr/local/hive
  ```

### 4. **MySQL** (推荐，用于 Metastore)
- **版本要求**: MySQL 5.7+ 或 MySQL 8.0+
- **用途**: 存储 Hive 的元数据（表结构、分区信息等）
- **安装方式**:
  ```bash
  # 使用 Homebrew 安装
  brew install mysql
  
  # 启动 MySQL 服务
  brew services start mysql
  ```

### 5. **SSH** (必需，用于 Hadoop)
- **用途**: Hadoop 需要 SSH 进行节点间通信
- **安装方式**:
  ```bash
  # macOS 通常已预装 SSH，检查是否可用
  ssh -V
  
  # 配置免密登录（Hadoop 需要）
  ssh-keygen -t rsa -P '' -f ~/.ssh/id_rsa
  cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys
  chmod 0600 ~/.ssh/authorized_keys
  ```

---

## 📦 完整安装步骤

### 步骤 1: 安装 Homebrew（如果未安装）

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 步骤 2: 安装 Java JDK

```bash
# 安装 OpenJDK 8
brew install openjdk@8

# 配置环境变量
echo 'export JAVA_HOME=$(/usr/libexec/java_home -v 8)' >> ~/.zshrc
echo 'export PATH=$JAVA_HOME/bin:$PATH' >> ~/.zshrc
source ~/.zshrc

# 验证安装
java -version
```

### 步骤 3: 安装 Hadoop

```bash
# 安装 Hadoop
brew install hadoop

# 或手动安装（推荐，便于配置）
cd /usr/local
wget https://archive.apache.org/dist/hadoop/common/hadoop-3.3.6/hadoop-3.3.6.tar.gz
tar -xzf hadoop-3.3.6.tar.gz
ln -s hadoop-3.3.6 hadoop

# 配置环境变量
echo 'export HADOOP_HOME=/usr/local/hadoop' >> ~/.zshrc
echo 'export PATH=$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$PATH' >> ~/.zshrc
source ~/.zshrc
```

### 步骤 4: 安装 Hive

```bash
# 安装 Hive
brew install hive

# 或手动安装
cd /usr/local
wget https://archive.apache.org/dist/hive/hive-3.1.3/apache-hive-3.1.3-bin.tar.gz
tar -xzf apache-hive-3.1.3-bin.tar.gz
ln -s apache-hive-3.1.3-bin hive

# 配置环境变量
echo 'export HIVE_HOME=/usr/local/hive' >> ~/.zshrc
echo 'export PATH=$HIVE_HOME/bin:$PATH' >> ~/.zshrc
source ~/.zshrc
```

### 步骤 5: 安装 MySQL（用于 Metastore）

```bash
# 安装 MySQL
brew install mysql

# 启动 MySQL 服务
brew services start mysql

# 创建 Hive 元数据库
mysql -u root -p
```

在 MySQL 中执行：
```sql
CREATE DATABASE metastore_db CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
CREATE USER 'hive'@'localhost' IDENTIFIED BY 'hive123';
GRANT ALL PRIVILEGES ON metastore_db.* TO 'hive'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 步骤 6: 配置 Hadoop

编辑 `$HADOOP_HOME/etc/hadoop/core-site.xml`:
```xml
<configuration>
    <property>
        <name>fs.defaultFS</name>
        <value>hdfs://localhost:9000</value>
    </property>
</configuration>
```

编辑 `$HADOOP_HOME/etc/hadoop/hdfs-site.xml`:
```xml
<configuration>
    <property>
        <name>dfs.replication</name>
        <value>1</value>
    </property>
    <property>
        <name>dfs.namenode.name.dir</name>
        <value>/usr/local/hadoop/data/namenode</value>
    </property>
    <property>
        <name>dfs.datanode.data.dir</name>
        <value>/usr/local/hadoop/data/datanode</value>
    </property>
</configuration>
```

### 步骤 7: 配置 Hive

编辑 `$HIVE_HOME/conf/hive-site.xml`:
```xml
<configuration>
    <property>
        <name>javax.jdo.option.ConnectionURL</name>
        <value>jdbc:mysql://localhost:3306/metastore_db?createDatabaseIfNotExist=true</value>
    </property>
    <property>
        <name>javax.jdo.option.ConnectionDriverName</name>
        <value>com.mysql.cj.jdbc.Driver</value>
    </property>
    <property>
        <name>javax.jdo.option.ConnectionUserName</name>
        <value>hive</value>
    </property>
    <property>
        <name>javax.jdo.option.ConnectionPassword</name>
        <value>hive123</value>
    </property>
    <property>
        <name>hive.metastore.warehouse.dir</name>
        <value>/user/hive/warehouse</value>
    </property>
</configuration>
```

下载 MySQL JDBC 驱动：
```bash
cd $HIVE_HOME/lib
wget https://repo1.maven.org/maven2/mysql/mysql-connector-java/8.0.33/mysql-connector-java-8.0.33.jar
```

### 步骤 8: 初始化 Hive Metastore

```bash
# 初始化元数据库
$HIVE_HOME/bin/schematool -dbType mysql -initSchema
```

### 步骤 9: 启动服务

```bash
# 1. 格式化 HDFS（仅首次需要）
hdfs namenode -format

# 2. 启动 Hadoop
start-dfs.sh

# 3. 创建 Hive 目录
hdfs dfs -mkdir -p /user/hive/warehouse
hdfs dfs -chmod g+w /user/hive/warehouse

# 4. 启动 Hive Metastore（后台运行）
hive --service metastore &

# 5. 启动 HiveServer2（可选，用于远程连接）
hive --service hiveserver2 &
```

### 步骤 10: 验证安装

```bash
# 启动 Hive CLI
hive

# 在 Hive 中执行测试
SHOW DATABASES;
CREATE TABLE test (id INT, name STRING);
SHOW TABLES;
```

---

## 🔄 从 MySQL 迁移到 Hive

### 方案 1: 使用 Sqoop（推荐）

```bash
# 安装 Sqoop
brew install sqoop

# 从 MySQL 导入数据到 Hive
sqoop import \
  --connect jdbc:mysql://localhost:3306/py_tv \
  --username root \
  --password 123456 \
  --table tv \
  --hive-import \
  --hive-database default \
  --hive-table tv \
  --create-hive-table
```

### 方案 2: 使用 Python 脚本迁移

```python
# 从 MySQL 读取数据，写入 Hive
import pymysql
from pyhive import hive

# 1. 从 MySQL 读取
mysql_conn = pymysql.connect(host='localhost', user='root', password='123456', db='py_tv')
cursor = mysql_conn.cursor()
cursor.execute('SELECT * FROM tv')
data = cursor.fetchall()

# 2. 写入 Hive
hive_conn = hive.Connection(host='localhost', port=10000, database='default')
hive_cursor = hive_conn.cursor()
# 创建表
hive_cursor.execute('''
    CREATE TABLE IF NOT EXISTS tv (
        id STRING,
        media_id BIGINT,
        title STRING,
        actor STRING,
        tags STRING,
        orders BIGINT,
        created TIMESTAMP,
        updated TIMESTAMP,
        number STRING,
        rate_count INT,
        rate_source DOUBLE
    ) STORED AS PARQUET
''')
# 插入数据...
```

---

## ⚠️ 注意事项

### 1. **Mac M1/M2 芯片兼容性**
- Hadoop 和 Hive 在 Apple Silicon 上可能需要使用 Rosetta 2 运行
- 建议使用 Homebrew 安装，它会自动处理兼容性问题

### 2. **资源消耗**
- Hadoop 和 Hive 需要较多内存（建议至少 8GB RAM）
- HDFS 需要磁盘空间存储数据

### 3. **单机模式限制**
- 本机安装通常是单机模式（伪分布式）
- 不适合生产环境，仅用于开发和测试

### 4. **替代方案**
如果觉得安装配置复杂，可以考虑：
- **Docker 方式**: 使用 Docker 镜像运行 Hadoop + Hive
- **云服务**: 使用阿里云 E-MapReduce、AWS EMR 等
- **轻量级方案**: 使用 Spark SQL（可以读取 Hive 表，但不需要完整 Hadoop 环境）

---

## 🐳 Docker 简化方案（推荐）

如果觉得手动安装复杂，可以使用 Docker：

```bash
# 拉取 Hadoop + Hive Docker 镜像
docker pull bde2020/hadoop-namenode:latest
docker pull bde2020/hadoop-datanode:latest
docker pull bde2020/hive:latest

# 或使用 docker-compose
# 创建 docker-compose.yml 文件
```

---

## 📚 相关资源

- **Hadoop 官方文档**: https://hadoop.apache.org/docs/
- **Hive 官方文档**: https://hive.apache.org/
- **Homebrew 官网**: https://brew.sh/
- **MySQL JDBC 驱动**: https://dev.mysql.com/downloads/connector/j/

---

## ✅ 验证清单

安装完成后，请确认：

- [ ] `java -version` 显示 Java 8 或 11
- [ ] `hadoop version` 显示 Hadoop 版本
- [ ] `hive --version` 显示 Hive 版本
- [ ] `hdfs dfsadmin -report` 显示 HDFS 状态
- [ ] `hive` 命令可以启动 Hive CLI
- [ ] MySQL 中 `metastore_db` 数据库已创建
- [ ] 可以在 Hive 中创建表和查询数据

---

**文档创建日期**: 2025年1月  
**适用系统**: macOS (Intel 和 Apple Silicon)

