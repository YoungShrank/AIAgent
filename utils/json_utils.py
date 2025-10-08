import re
import json
class JsonUtil:
    @staticmethod
    def remove_redundant_flash(json_str: str):
        return re.sub("\\\\+", "\\\\", json_str)
    
    @staticmethod
    def dump_slim_flash(data):
        return JsonUtil.remove_redundant_flash(json.dumps(data))


if __name__ == "__main__":
    result = JsonUtil.remove_redundant_flash("{result:'\\\\\\\\\\\\\\\\'}")
    
    print(result)
    print(JsonUtil.dump_slim_flash({"\\\\\\\\\\":"\\\\\\\\\\\\"}))
