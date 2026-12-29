import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from example_interfaces.srv import AddTwoInts


class CommandStat(Node):
    def __init__(self):
        super().__init__('command_stat')
        # 分别累计收到的 backup 和 stop 次数，report 时也不清零
        self.backup_count = 0
        self.stop_count = 0
        # 订阅 /command，类型和队列深度与发布者保持一致
        self.subscription = self.create_subscription(
            String, '/command', self.command_callback, 10)
        # 创建求和服务客户端
        self.client = self.create_client(AddTwoInts, '/add_two_ints_srv')

    def command_callback(self, msg):
        cmd = msg.data
        if cmd == 'backup':
            self.backup_count += 1
            # backup 对应速度 -0.2，打印原指令、速度和两项计数
            self.get_logger().info(
                f'指令: {cmd}, 速度: -0.2, backup_count={self.backup_count}, stop_count={self.stop_count}')
        elif cmd == 'stop':
            self.stop_count += 1
            # stop 对应速度 0.0
            self.get_logger().info(
                f'指令: {cmd}, 速度: 0.0, backup_count={self.backup_count}, stop_count={self.stop_count}')
        elif cmd == 'report':
            # 收到 report 不改计数，发起求和请求
            self.request_report()
        else:
            # 未知指令只提示，不计数、不请求服务
            self.get_logger().warning(f'未知指令: {cmd}')

    def request_report(self):
        # 服务不在线最多等 0.1 秒，跳过这次请求且不补发
        if not self.client.wait_for_service(timeout_sec=0.1):
            self.get_logger().info('等待服务上线')
            return

        # 组装请求：a 填 backup 次数，b 填 stop 次数
        req = AddTwoInts.Request()
        req.a = self.backup_count
        req.b = self.stop_count
        a = req.a
        b = req.b

        def done_cb(fut):
            # 从服务端响应里读取真实 sum 并打印
            response = fut.result()
            self.get_logger().info(f'report a={a} b={b} sum={response.sum}')

        # 异步调用服务并注册完成回调，避免阻塞订阅
        future = self.client.call_async(req)
        future.add_done_callback(done_cb)


def main(args=None):
    rclpy.init(args=args)
    node = CommandStat()
    try:
        # 持续处理订阅回调和服务响应回调
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
