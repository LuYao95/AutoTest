"""
直接使用Login_Token.py中的功能测试登录
"""

import logging
import sys
from Login_Token import main

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("login_test_direct.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logger.info("="*50)
    logger.info("直接调用Login_Token.py中的main函数测试登录")
    
    try:
        # 直接调用Login_Token.py中的main函数
        main()
        logger.info("Login_Token.py的main函数执行完成")
    except Exception as e:
        logger.error(f"执行Login_Token.py的main函数时发生异常: {str(e)}")
