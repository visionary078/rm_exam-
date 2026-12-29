import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class SumServer(Node):
    def __init__(self):
        super().__init__('sum_server')
        # 创建求和服务 /add_two_ints_srv，等待客户端请求
        self.service = self.create_service(
            AddTwoInts, '/add_two_ints_srv', self.handle_add_two_ints)
        self.get_logger().info('求和服务端启动成功')

    def handle_add_two_ints(self, request, response):
        # 打印客户端发来的 a 和 b
        self.get_logger().info(f'收到请求: a={request.a}, b={request.b}')
        # 计算两数之和写入 response.sum 并返回
        response.sum = request.a + request.b
        return response


def main(args=None):
    rclpy.init(args=args)
    node = SumServer()
    try:
        # 持续运行，连续处理多次请求
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
