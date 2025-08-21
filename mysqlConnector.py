
import mysql.connector
class DatabaseConnection:
    def __init__(self, host, port, database, user, password):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.connection = None

    def connect(self):
        """连接到数据库"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            print("数据库连接成功")
        except mysql.connector.Error as e:
            print(f"数据库连接失败: {e}")

    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            print("数据库连接已关闭")

    def execute_query(self, query, params=None):
        """执行查询"""
        if not self.connection:
            raise ValueError("数据库未连接")

        cursor = self.connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            self.connection.commit()
            print("查询执行成功")
        except mysql.connector.Error as e:
            print(f"查询执行失败: {e}")
        finally:
            cursor.close()

    def fetch_data(self, query, params=None):
        """执行查询并返回结果"""
        if not self.connection:
            raise ValueError("数据库未连接")

        cursor = self.connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            rows = cursor.fetchall()
            return rows
        except mysql.connector.Error as e:
            print(f"查询执行失败: {e}")
            return []
        finally:
            cursor.close()

# 使用示例
if __name__ == "__main__":
    # 测试数据库192.168.110.81
    db = DatabaseConnection(
        host="47.238.214.9",
        port=13306,
        database="wallet_depot",
        user="root",
        password="biya1234"
    )
    db.connect()

    # # 创建表
    # create_table_query = """
    # CREATE TABLE IF NOT EXISTS users (
    #     id INT AUTO_INCREMENT PRIMARY KEY,
    #     name VARCHAR(100) NOT NULL,
    #     age INT NOT NULL
    # );
    # """
    # db.execute_query(create_table_query)

    # 插入数据
    # insert_query = "INSERT INTO users (name, age) VALUES (%s, %s)"
    # db.execute_query(insert_query, ("Alice", 25))
    # db.execute_query(insert_query, ("Bob", 30))

    # 查询数据
    select_query = "SELECT * FROM biya_user"
    results = db.fetch_data(select_query)
    print(results[0][0])
    for row in results:
        print(row)

    # 关闭连接
    db.close()