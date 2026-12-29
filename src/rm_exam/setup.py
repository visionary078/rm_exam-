from setuptools import find_packages, setup

# 功能包名称
package_name = 'rm_exam'

setup(
    name=package_name,
    version='0.0.0',
    # 自动查找 rm_exam Python 包
    packages=find_packages(exclude=['test']),
    data_files=[
        # 安装 ament 索引文件，让 ROS 2 能发现这个功能包
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        # 安装功能包清单
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='student',
    maintainer_email='student@example.com',
    description='ROS 2 指令发布、计数与求和服务',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        # ros2 run rm_exam <命令名> 会调用对应模块中的 main 函数
        'console_scripts': [
            'command_pub = rm_exam.command_pub:main',
            'command_stat = rm_exam.command_stat:main',
            'sum_server = rm_exam.sum_server:main',
        ],
    },
)
