class ProblemStack:
    """问题堆栈管理器"""
    def __init__(self):
        self.stack = []
    
    def push(self, problems: list[str]) -> str:
        """批量压入问题"""
        problems.reverse()
        self.stack.extend(problems)
        return self.current_focus()
    
    def pop(self) -> str:
        """弹出已解决问题"""
        if not self.stack:
            return "问题栈已空"
        solved = self.stack.pop()
        status = f"已解决：{solved}"
        if self.stack:
            status += f"\n当前焦点问题更新为：{self.current()}"
        else:
            status += "\n无待解决问题"
        return status
    
    def current(self) -> str:
        """获取栈顶问题"""
        return self.stack[-1] if self.stack else "无待解决问题"
    
    def current_focus(self) -> str:
        """获取栈顶问题提示"""
        return f"问题栈大小：{len(self.stack)}， 当前焦点问题：{self.current()}"
    
    def is_empty(self) -> bool:
        return len(self.stack) == 0
    
    def dispatch_command(self, cmd: str) -> str:
        """
        命令调度入口,返回堆栈操作结果
        示例命令：
        - push 如何实现用户认证&&&数据库设计
        - pop
        - nop 
        """
        cmd = cmd.strip()
        try:
            if cmd.startswith("push"):
                problems = [p.strip() for p in cmd[4:].strip().split("&&&")]
                return self.push(problems)
            elif cmd == "pop":
                return self.pop()
            elif cmd == "nop":
                pass
                return self.current_focus()
            else:
                return f"未知命令：{cmd}; 正确格式：push <问题> &&& <问题>... 或者 pop"
        except Exception as e:
            return f"命令执行错误：{str(e)}"
    
    def add_to_result(self, result: dict, info: str):
        """
        将问题栈加到结果中
        """
        result["problem_info"] = info

    def __str__(self):
        return f"问题栈：{self.stack}"

if __name__ == "__main__":
    problem_stack = ProblemStack()
    result = {}
    info = problem_stack.dispatch_command("  push 如何实现用户认证&&&数据库设计")
    problem_stack.add_to_result(result, info)
    print(result)
    info = problem_stack.dispatch_command("  pop")
    problem_stack.add_to_result(result, info)
    print(result)