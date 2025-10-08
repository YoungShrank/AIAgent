
import logging
logging.basicConfig(level=logging.INFO)

class ThreadInterruptUtil:
    """
    线程中断器
    """
    INT = False
    state_machine = {
        0:{"y":1,"else":0},
        1:{"x":2, "else":0},
        2:{"k":3,"else":0},
        3:{"e":4,"else":0}
    }
    STATE = 0
    @staticmethod
    def thread_interruptible(func):
        def wrapper(*args, **kwargs):
            logging.info("检查中断信号: %s", ThreadInterruptUtil.INT)
            if ThreadInterruptUtil.INT:
                raise KeyboardInterrupt("任务已被中断")
            return func(*args, **kwargs)
        return wrapper
    
    @staticmethod
    def reset_interruptor():
        ThreadInterruptUtil.INT = False
    
    @staticmethod
    def is_interrupted():
        return ThreadInterruptUtil.INT

    @staticmethod
    def start_interruptor():
        import keyboard
        def on_key_press(event):
            if event.name in ["y", "x", "k", 'e']:
                ThreadInterruptUtil.STATE = ThreadInterruptUtil.state_machine[ThreadInterruptUtil.STATE].get(event.name, 0)
            if ThreadInterruptUtil.STATE == 4:
                ThreadInterruptUtil.INT = True
                ThreadInterruptUtil.STATE = 0
                logging.info("中断信号已发出")
        keyboard.on_press(on_key_press)