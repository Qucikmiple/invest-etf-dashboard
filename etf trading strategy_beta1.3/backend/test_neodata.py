import sys
sys.path.insert(0, 'C:/Users/smipl/.workbuddy/skills/NeoData金融搜索服务/scripts')
import json

# 直接调用query.py的main逻辑
from query import main
import io

# 重定向stdout
old_stdout = sys.stdout
sys.stdout = io.StringIO()

try:
    sys.argv = ['query.py', '--query', '今日A股热门板块新闻', '--data-type', 'doc']
    main()
except Exception as e:
    print(f"Error: {e}", file=old_stdout)

output = sys.stdout.getvalue()
sys.stdout = old_stdout

# 写入文件
with open('neodata_test.json', 'w', encoding='utf-8') as f:
    f.write(output)

print(f"Output length: {len(output)}")
print(output[:500])
