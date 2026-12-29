# rm_exam：ROS 2 指令接收与统计

`rm_exam` 是一个 ament_python 功能包，只处理模拟消息，不连接实车。本次在 Ubuntu 24.04.5 LTS、ROS 2 Jazzy 和 Python 3.12.3 上实际编译并运行。

| 节点 | 功能 |
| --- | --- |
| `command_pub` | 每秒向 `/command`（`std_msgs/msg/String`，深度 10）发布一条指令，循环发送 `backup → stop → backup → bad → report`。 |
| `command_stat` | 订阅 `/command`，累计 `backup` 和 `stop` 的次数；收到 `report` 时异步调用求和服务。计数不会在运行过程中清零。 |
| `sum_server` | 提供 `/add_two_ints_srv`（`example_interfaces/srv/AddTwoInts`），计算并返回两个整数的和。 |

## 编译

安装 ROS 2 以及 `rclpy`、`std_msgs`、`example_interfaces` 和 colcon。工作空间中应包含 `src/rm_exam`。

```bash
cd /workspace/rm_exam_ws
source /opt/ros/jazzy/setup.bash   # 其他 ROS 2 版本请换成对应的发行版名称
colcon build
source install/setup.bash
```

修改代码后需要重新执行 `colcon build`。

## 运行顺序

打开三个终端，每个终端都先加载环境：

```bash
cd /workspace/rm_exam_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

1. 终端一，启动服务端：
   ```bash
   ros2 run rm_exam sum_server
   ```
2. 终端二，启动统计节点：
   ```bash
   ros2 run rm_exam command_stat
   ```
3. 等待约 1～2 秒，让节点完成发现，然后在终端三启动发布者，避免丢失开头的消息：
   ```bash
   ros2 run rm_exam command_pub
   ```

在各终端按 Ctrl+C 结束节点。重新启动 `command_stat` 后，计数从 0 开始。

要测试服务离线：先启动 `command_stat`，再启动 `command_pub`；等第一次 `report` 打印“等待服务上线”后，在第二次 `report` 之前启动 `sum_server`。离线期间跳过的请求不会补发。

## 一次 report 的处理过程

1. `command_pub` 的定时器把 `report` 发布到 `/command`。
2. `command_stat.command_callback()` 读取 `msg.data`，不改变计数，调用 `request_report()`。
3. 客户端最多等待 0.1 秒检查服务。服务不可用时打印“等待服务上线”并返回，继续接收后续消息。
4. 服务可用时，把当前两个计数分别填入 `req.a` 和 `req.b`，调用一次 `call_async()`，并用内部回调函数 `done_cb()` 保存本次请求的数值。
5. `sum_server` 打印收到的 `a` 和 `b`，计算 `response.sum` 并返回。
6. `command_stat` 的完成回调通过 `future.result()` 读取真实响应并打印。两段代码都由 `rclpy.spin()` 调度。

## 实际运行示例

以下内容来自真实的 `ros2 run` 进程日志，按时间合并。每一行 ROS 日志均为原始输出。运行约 12 秒，因此第二轮结束后还出现了第三轮的第一条 `backup`。

### 场景一：服务始终在线

```text
--- 启动 ros2 run rm_exam sum_server ---
--- 启动 ros2 run rm_exam command_stat ---
[INFO] [1798545435.376769300] [sum_server]: 求和服务端启动成功
--- 启动 ros2 run rm_exam command_pub ---
[INFO] [1798545436.927584496] [command_pub]: 发布者启动成功
[INFO] [1798545437.916663752] [command_pub]: 发布指令: backup
[INFO] [1798545437.926526360] [command_stat]: 指令: backup, 速度: -0.2, backup_count=1, stop_count=0
[INFO] [1798545438.916602970] [command_pub]: 发布指令: stop
[INFO] [1798545438.917041619] [command_stat]: 指令: stop, 速度: 0.0, backup_count=1, stop_count=1
[INFO] [1798545439.916627780] [command_pub]: 发布指令: backup
[INFO] [1798545439.917035259] [command_stat]: 指令: backup, 速度: -0.2, backup_count=2, stop_count=1
[INFO] [1798545440.916586929] [command_pub]: 发布指令: bad
[WARN] [1798545440.917176453] [command_stat]: 未知指令: bad
[INFO] [1798545441.916596094] [command_pub]: 发布指令: report
[INFO] [1798545441.917622260] [sum_server]: 收到请求: a=2, b=1
[INFO] [1798545441.918506750] [command_stat]: report a=2 b=1 sum=3
[INFO] [1798545442.916599900] [command_pub]: 发布指令: backup
[INFO] [1798545442.917003507] [command_stat]: 指令: backup, 速度: -0.2, backup_count=3, stop_count=1
[INFO] [1798545443.916766985] [command_pub]: 发布指令: stop
[INFO] [1798545443.917313563] [command_stat]: 指令: stop, 速度: 0.0, backup_count=3, stop_count=2
[INFO] [1798545444.916727119] [command_pub]: 发布指令: backup
[INFO] [1798545444.917115137] [command_stat]: 指令: backup, 速度: -0.2, backup_count=4, stop_count=2
[INFO] [1798545445.916729730] [command_pub]: 发布指令: bad
[WARN] [1798545445.917111867] [command_stat]: 未知指令: bad
[INFO] [1798545446.916696620] [command_pub]: 发布指令: report
[INFO] [1798545446.917661766] [sum_server]: 收到请求: a=4, b=2
[INFO] [1798545446.918373454] [command_stat]: report a=4 b=2 sum=6
[INFO] [1798545447.916661319] [command_pub]: 发布指令: backup
[INFO] [1798545447.917058364] [command_stat]: 指令: backup, 速度: -0.2, backup_count=5, stop_count=2
--- 场景 1 验证通过；首次发布间隔 0.989s ---
```

### 场景二：第一轮服务离线，第二轮上线

启动发布者约 7 秒后启动服务端。

```text
--- 启动 ros2 run rm_exam command_stat ---
--- 启动 ros2 run rm_exam command_pub ---
[INFO] [1798545451.108533113] [command_pub]: 发布者启动成功
[INFO] [1798545452.100051280] [command_pub]: 发布指令: backup
[INFO] [1798545452.110377058] [command_stat]: 指令: backup, 速度: -0.2, backup_count=1, stop_count=0
[INFO] [1798545453.099985333] [command_pub]: 发布指令: stop
[INFO] [1798545453.100395491] [command_stat]: 指令: stop, 速度: 0.0, backup_count=1, stop_count=1
[INFO] [1798545454.099972021] [command_pub]: 发布指令: backup
[INFO] [1798545454.100365916] [command_stat]: 指令: backup, 速度: -0.2, backup_count=2, stop_count=1
[INFO] [1798545455.100217244] [command_pub]: 发布指令: bad
[WARN] [1798545455.100616962] [command_stat]: 未知指令: bad
[INFO] [1798545456.100222738] [command_pub]: 发布指令: report
[INFO] [1798545456.350868345] [command_stat]: 等待服务上线
[INFO] [1798545457.099987738] [command_pub]: 发布指令: backup
[INFO] [1798545457.100381054] [command_stat]: 指令: backup, 速度: -0.2, backup_count=3, stop_count=1
--- 启动 ros2 run rm_exam sum_server ---
[INFO] [1798545458.100032666] [command_pub]: 发布指令: stop
[INFO] [1798545458.100304371] [command_stat]: 指令: stop, 速度: 0.0, backup_count=3, stop_count=2
[INFO] [1798545458.101897136] [sum_server]: 求和服务端启动成功
[INFO] [1798545459.099982492] [command_pub]: 发布指令: backup
[INFO] [1798545459.100392371] [command_stat]: 指令: backup, 速度: -0.2, backup_count=4, stop_count=2
[INFO] [1798545460.100026359] [command_pub]: 发布指令: bad
[WARN] [1798545460.100436140] [command_stat]: 未知指令: bad
[INFO] [1798545461.100005267] [command_pub]: 发布指令: report
[INFO] [1798545461.101089952] [sum_server]: 收到请求: a=4, b=2
[INFO] [1798545461.101816388] [command_stat]: report a=4 b=2 sum=6
[INFO] [1798545462.100004491] [command_pub]: 发布指令: backup
[INFO] [1798545462.100495528] [command_stat]: 指令: backup, 速度: -0.2, backup_count=5, stop_count=2
--- 场景 2 验证通过；首次发布间隔 0.992s ---
```

## AI 使用情况

使用ai完成部分中文注释的编写和代码验证排错以及github材料的打包

