# Лабораторная работа: мобильный манипулятор (Wild Thumper + Puma 560)

В этой работе я объединил в одного робота две части, которые до этого жили раздельно:
вездеходную платформу Wild Thumper и манипулятор в стиле Puma 560. Всё работает в Gazebo Harmonic
на ROS 2 Humble. Платформа управляется через ArduPilot SITL и консоль MAVProxy, а манипулятор — из ROS 2
через `ros2_control` и `joint_trajectory_controller`. Это два независимых контура управления, они
работают одновременно.

**Запись демонстрации (экран с управлением платформой и манипулятором одновременно): https://disk.yandex.ru/i/RFI7HHGcrbMJzA**

## Что получилось

- Платформа и манипулятор описаны одним файлом `src/basic_robot/models/mobile_manipulator.urdf.xacro`.
  Платформа лежит в `wildthumper.urdf.xacro` (я переписал её из прежнего `model.sdf`, потому что
  `gz_ros2_control` читает описание робота из URDF/xacro, а не из SDF). Манипулятор лежит в
  `puma_560_arm.urdf.xacro`.
- Основание манипулятора закреплено на верхней пластине платформы неподвижным (`fixed`) соединением
  `arm_mount_joint`.
- Манипулятор я уменьшил примерно втрое (коэффициент 0.3 по длинам, массы пересчитаны соответственно).
  Оригинальный Puma 560 тяжелее самой платформы в несколько раз и шире её верхней пластины, так что
  в натуральную величину на платформу он бы не поместился. Получилась рука массой около полукилограмма
  (при общей массе робота около трёх с половиной килограммов).
- Я убрал у манипулятора «рельсы» (поступательные соединения и звено `world`), которые были в
  оригинальной модели. Остались шесть вращательных суставов `j1`–`j6`.
- Ограничения суставов выставлены так, чтобы рука не могла задеть корпус платформы. Для этого пришлось
  ограничить сустав `j2` диапазоном от 0 до 90°: исходный диапазон позволял руке опуститься в верхнюю
  пластину. (Зазор между рукой и платформой я считал по геометрии, а не просто на глаз.)
- Платформа остаётся управляемой через `ArduPilotPlugin` и `wildthumper.parm`, как и раньше.

Старые запуски (`gazebo-example-start.sh`, `gazebo-mobile-robot-start.sh`) я не трогал, они работают как работали.

## Что нужно заранее

Я работаю в GitHub Codespace на Ubuntu 22.04 с ROS 2 Humble и Gazebo Harmonic (окружение собирается из
`.devcontainer/`). Такой выбор обоснован следующим: во-первых, у меня образовался недостаток SSD на ноутбуке, который решить пока нет возможности. Во-вторых, у меня Mac, а ROS 2 Humble рассчитан на Ubuntu 22.04, поэтому пришлось бы поднимать виртуальную машину с Ubuntu и
настраивать её, а в Codespace готовая Linux-среда с рабочим столом в браузере (noVNC) создаётся из
репозитория. Цена этого решения — слабое железо: 4 ядра и нет видеокарты, поэтому Gazebo и RViz
отрисовываются программно и работают медленно (подробнее ниже). Кроме этого нужно следующее.

1. **Два пакета, которые собираются из исходников отдельно от репозитория**, потому что готовые apt-пакеты
   `ros-humble-gz-ros2-control` и `ros-humble-ros-gz*` рассчитаны на Gazebo Fortress и с Harmonic
   конфликтуют (поэтому их ставить не надо). Я собирал их в `~/plugins_ws`:

       mkdir -p ~/plugins_ws/src && cd ~/plugins_ws/src
       git clone -b humble https://github.com/ros-controls/gz_ros2_control
       git clone -b humble https://github.com/ros/sdformat_urdf
       cd ~/plugins_ws
       colcon build --packages-up-to gz_ros2_control sdformat_urdf --allow-overriding sdformat_urdf --cmake-args -DBUILD_TESTING=OFF

   и добавил в `~/.bashrc` строку `source ~/plugins_ws/install/setup.bash`.

2. **Подмодули и плагин ArduPilot для Gazebo.** После клонирования репозитория:

       git submodule update --init --depth 1
       (cd ./3rdparty/ardupilot_gazebo && mkdir -p build && cd build && cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_POLICY_VERSION_MINIMUM=3.5 && make -j4)

3. **Зависимости ArduPilot** (из каталога `3rdparty/ardupilot`):

       DO_AP_STM_ENV=0 Tools/environment_install/install-prereqs-ubuntu.sh -y
       python3 -m pip install --user "setuptools<80"

   Последняя команда нужна, потому что более новый `setuptools` ломает `colcon`.
   Первый запуск `./sitl-start.sh` собирает `ardurover`, и это долго (у меня около 25 минут). Дальше
   запуски быстрые.

## Сборка

    ./build-packages.sh
    source ./install/local_setup.bash

Сборка должна пройти без ошибок и предупреждений.

## Запуск

Каждую команду ниже я запускаю в **отдельном новом терминале**. Если в терминале уже запускались другие
скрипты, переменные окружения могут накопиться, и однажды у меня из-за этого Gazebo просто зависал на
загрузке мира. Перед новым запуском я останавливаю всё оставшееся от предыдущего:

    pkill -9 -f "gz sim"; pkill -9 -f rviz2; pkill -9 -f sim_vehicle; pkill -9 -f ardurover; pkill -9 -f mavproxy; pkill -9 -f robot_state_publisher; pkill -9 -f parameter_bridge; pkill -9 -f "ros2 launch"

### 1. Симуляция

    ./mobile-manipulator-start.sh

Один launch-файл (`src/basic_robot/launch/mobile_manipulator.launch.py`) поднимает Gazebo с миром
`smalltown.sdf`, `robot_state_publisher`, мост `ros_gz_bridge` (часы и состояния суставов платформы),
создаёт робота в мире, запускает контроллеры манипулятора и открывает RViz2 с готовой конфигурацией.
На всех узлах включено `use_sim_time`, так что время везде общее (из Gazebo).

Загрузка занимает от одной до двух минут: мир довольно тяжёлый, а контроллеры стартуют только после того,
как робот создан. Проверить, что они поднялись, можно так:

    ros2 control list_controllers

Оба контроллера, `joint_state_broadcaster` и `joint_trajectory_controller`, должны быть в состоянии `active`.

Железо Codespaces слабое (4 ядра, без видеокарты), и Gazebo с окном вместе с RViz отрисовываются
программно. Из-за этого симуляция идёт заметно медленнее реального времени: счётчик RTF в Gazebo
показывает порядка 20 %, то есть секунда симуляции занимает около пяти секунд настоящего времени.
Также из-за этого окно Gazebo иногда долго остаётся пустым.

### 2. ArduPilot SITL

В другом терминале, когда симуляция уже загрузилась:

    ./sitl-start.sh

Откроются консоль MAVProxy, окно карты и окно самого `ardurover`. Сообщения вроде
`No module named 'wx.svg'`, `Failed to download /SRTM3/...` и `Unable to import Axes3D` безобидны.

Если в консоли пишет `link 1 down` и команды не проходят, значит компьютер перегружен: SITL и Gazebo
работают в связке и ждут друг друга, а Gazebo с RViz отнимают почти все ядра. У меня помогало
закрыть лишние окна (например, RViz) на время поездки.

### 3. Управление платформой из MAVProxy

В командной строке MAVProxy. Между командами я делаю паузу в несколько секунд, а ответы читаю в окне Console:

    mode manual
    arm throttle
    rc 3 1600
    rc 1 1600
    rc 1 1500
    rc 3 1500
    disarm

`rc 3` — газ (1600 — едем вперёд, 1500 — стоим), `rc 1` — руль (1600 — поворот, 1500 — прямо).

Сразу после запуска `arm throttle` может не пройти: ArduPilot ещё проверяет датчики и пишет
`Gyros inconsistent`. Достаточно подождать несколько секунд и повторить команду. Если пишет
`Throttle (RC3) is not neutral`, нужно сначала отправить `rc 3 1500` и `rc 1 1500`, а потом снова
`arm throttle`.

### 4. Управление манипулятором из ROS 2

В третьем терминале (после `source ./install/local_setup.bash`). Команда отправляет в контроллер
траекторию из одной точки, и рука плавно приходит в заданное положение за четыре секунды. Порядок
чисел такой: `j1, j2, j3, j4, j5, j6`, углы в радианах.

Исходное положение, рука поднята вертикально:

    ros2 topic pub --once /joint_trajectory_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "{joint_names: [j1,j2,j3,j4,j5,j6], points: [{positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 4}}]}"

Рука вытянута вбок (это самое неудобное для устойчивости положение, и я проверял платформу именно с ним):

    ros2 topic pub --once /joint_trajectory_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "{joint_names: [j1,j2,j3,j4,j5,j6], points: [{positions: [1.57, 1.57, 0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 4}}]}"

Рука поднята и согнута, запястье повёрнуто:

    ros2 topic pub --once /joint_trajectory_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "{joint_names: [j1,j2,j3,j4,j5,j6], points: [{positions: [1.0, 1.2, 0.5, 0.0, 0.5, 0.0], time_from_start: {sec: 4}}]}"

Пределы суставов: `j1` — от −π до π, `j2` — от 0 до π/2, `j3`–`j6` — от −π/2 до π/2. Значения за
пределами лучше не отправлять: ограничение на `j2` как раз и защищает платформу от удара рукой.

Платформу и руку можно двигать одновременно: они не мешают друг другу, потому что платформой управляет
ArduPilot, а рукой — `ros2_control`.

## Что показывает RViz

Конфигурация `rviz/mobile_manipulator.rviz` открывается сама. В ней фиксированная система координат
`base_footprint`, модель робота (`RobotModel`) и дерево TF. Когда всё работает, видно платформу с рукой на
верхней пластине, колёса вращаются при движении, а звенья руки перемещаются при командах. В панели
Displays у TF не должно быть красных ошибок. Состояния суставов приходят в `/joint_states`: суставы
платформы (колёса и подвеска) через мост из Gazebo, суставы руки от `joint_state_broadcaster`.
Каждый сустав публикуется ровно один раз.

---

_старый исходный README_

# ROS2 Workspace

Collection of packages from ROS2 For Beginners course.

## ROS2 Setup

Compatible with Ubuntu 22.04 and ROS2 Humble Hawksbill. 

### Add Repository

    sudo apt install software-properties-common
    sudo add-apt-repository universe
    sudo apt update && sudo apt install curl -y
    sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
    sudo apt update
    sudo apt upgrade

 
### Install ROS2 Humble Hawksbill

    sudo apt install ros-humble-desktop ros-dev-tools

### Add to ~/.bashrc

    # ROS
    source /opt/ros/humble/setup.bash
    source /usr/share/colcon_argcomplete/hook/colcon-argcomplete.bash

## Build

### Build all workspace packages or only one of them

    colcon build

    colcon build --packages-select my_robot_interfaces
    colcon build --packages-select my_robot_bringup
    colcon build --packages-select my_cpp_pkg
    colcon build --packages-select my_py_pkg --symlink-install
    colcon build --packages-select basic_robot --symlink-install

#### Build ArduPilot-Gazebo from sources

    (cd ./3rdparty/ardupilot_gazebo && mkdir -p build && cd build && cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_POLICY_VERSION_MINIMUM=3.5 && make -j4)

### Add executable to path

    source ./install/local_setup.bash

### Run packages individually

    ros2 run my_cpp_pkg cpp_node
    ros2 run my_cpp_pkg robot_news_station
    ros2 run my_cpp_pkg smartphone
    ros2 run my_cpp_pkg number_publisher
    ros2 run my_cpp_pkg number_counter
    ros2 run my_cpp_pkg add_two_ints_server
    ros2 run my_cpp_pkg add_two_ints_client_no_oop
    ros2 run my_cpp_pkg add_two_ints_client
    ros2 run my_cpp_pkg number_counter_reset_caller
    ros2 run my_cpp_pkg hw_status_publisher
    ros2 run my_cpp_pkg battery
    ros2 run my_cpp_pkg led_panel

    ros2 run my_py_pkg py_node
    ros2 run my_py_pkg robot_news_station
    ros2 run my_py_pkg smartphone
    ros2 run my_py_pkg number_publisher
    ros2 run my_py_pkg number_counter
    ros2 run my_py_pkg add_two_ints_server
    ros2 run my_py_pkg add_two_ints_client_no_oop
    ros2 run my_py_pkg add_two_ints_client
    ros2 run my_py_pkg number_counter_reset_caller
    ros2 run my_py_pkg hw_status_publisher
    ros2 run my_py_pkg battery
    ros2 run my_py_pkg led_panel

### Launch

    ros2 launch my_robot_bringup robot_news_station.launch.py
    ros2 launch my_robot_bringup number_app.launch.py

# Debug

    gz topic -e -t /world/default/pose/info -n 1 | grep -A 12 'name: "Puma560"'

    gz service -s /world/empty/set_pose \
    --reqtype gz.msgs.Pose --reptype gz.msgs.Boolean --timeout 1000 \
    --req 'name: "Puma560", position: {x: 1.0, y: 0.5, z: 0.0}'

    ros2 run tf2_ros tf2_echo world camera

    ros2 service call /detect_enable std_srvs/srv/SetBool "{data: true}"
