def test_replace():
    text = "1234567890"
    text = text.replace("123", "abc")
    print(text)
    # 正则替换
    text = "1234567[8]9[0]"
    import re
    text = re.sub(r"\[.*?\]", "", text)
    print(text)

if __name__ == "__main__":
    test_replace()