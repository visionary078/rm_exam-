import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class CommandPub(Node):
    def __init__(self):
        super().__init__('command_pub')
        # 按题目顺序循环发布的五条指令
        self.commands = ['backup', 'stop', 'backup', 'bad', 'report']
        self.index = 0
        # 发布到 /command，消息类型 String，队列深度 10
        self.publisher = self.create_publisher(String, '/command', 10)
        # 每秒发一条，启动约 1 秒后发第一条
        self.timer = self.create_timer(1.0, self.timer_callback)
        # 启动时只打印一次
        self.get_logger().info('发布者启动成功')

    def timer_callback(self):
        # 每次只发布当前下标对应的那一条指令
        msg = String()
        msg.data = self.commands[self.index]
        self.publisher.publish(msg)
        self.get_logger().info(f'发布指令: {msg.data}')

        # 发完一轮后回到开头循环
        self.index += 1
        if self.index == len(self.commands):
            self.index = 0


def main(args=None):
    rclpy.init(args=args)
    node = CommandPub()
    try:
        # 保持节点运行，等待定时器触发
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
