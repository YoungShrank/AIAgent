import logging
logging.basicConfig(level=logging.INFO)

class StructureParseUtil:

    """
    结构化文本解析工具
    """
    @staticmethod
    def md_title_parse(text: str, start: str = '###', end:None|str = None) -> list[tuple[str, str]]:
        """
        解析markdown标题格式文本（不一定以\\n结尾） 形如  `### a  xxx <end> ### b...`
        - text: 文本
        - start: 标题开头
        - end: 标题结尾，默认为None，即不指定结尾
        """
        title_body_list = []
        segments = text.split(start)
        for segment in segments:
            segment = segment.strip()
            if segment == '':
                continue
            logging.debug(f"segment: {segment}")
            title_body = segment.split(end, maxsplit = 1)
            if len(title_body) == 1:
                title_body.append('')
            title, body = title_body
            title_body_list.append((title.strip(), body.strip()))

        return title_body_list
    
    @staticmethod
    def md_specific_title_parse(text: str, titles: list[str], start: str = '###', end:None|str = None) -> dict[str, str]:
        """
        解析markdown标题格式文本，其中只有在titles列表中的标题才会被算作有效标题，其他标题会被当作正文
        - text: 文本
        - titles: 有效标题列表
        - start: 标题开头
        - end: 标题结尾，默认为None，即不指定结尾
        """
        title_body_dict = {}
        title_body_list = StructureParseUtil.md_title_parse(text, start, end)
        current_actual_body = ''
        current_title = ''
        for title, body in title_body_list:
            logging.debug(f"title: {title}")
            if title in titles:
                if current_title != '':
                    title_body_dict[current_title] = current_actual_body
                current_title = title # 开始新的标题
                logging.debug(f"current_title: {current_title}")
                current_actual_body = body
            else:
                current_actual_body += start + ' ' + title + (' ' if end is None else end) + body # 继续当前标题的正文
        # 最后一个标题
        if current_title != '':
            title_body_dict[current_title] = current_actual_body
        return title_body_dict
        
if __name__ == "__main__":
    print(StructureParseUtil.md_title_parse("### a  xxx <end>  fsfsaf <end>  ###b...", end = "<end>"))
    # md_specific_title_parse test
    print(StructureParseUtil.md_specific_title_parse("### a  xxx <end> ### c fsfsaf <end>  ###b ...", ['a', 'b']))