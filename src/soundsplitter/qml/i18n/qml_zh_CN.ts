<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="zh_CN" sourcelanguage="en_US">
<context>
    <name>CableManager</name>
    <message>
        <location filename="../../service/cable_manager.py" line="105"/>
        <source>PipeWire audio output did not appear within 10 seconds</source>
        <translation>10 秒内未检测到 PipeWire 音频输出设备</translation>
    </message>
    <message>
        <location filename="../../service/cable_manager.py" line="111"/>
        <source>Virtual cable %r created (pid=%d).</source>
        <translation>已创建虚拟音频设备 %r（pid=%d）。</translation>
    </message>
    <message>
        <location filename="../../service/cable_manager.py" line="133"/>
        <source>Virtual cable %r stopped.</source>
        <translation>已停止虚拟音频设备 %r。</translation>
    </message>
    <message>
        <location filename="../../service/cable_manager.py" line="137"/>
        <source>Timed out waiting for virtual cable %r process to exit.</source>
        <translation>等待虚拟音频设备 %r 进程退出超时。</translation>
    </message>
</context>
<context>
    <name>Daemon</name>
    <message>
        <location filename="../../service/daemon.py" line="38"/>
        <source>Failed to create state directory {!r}.</source>
        <translation>创建状态目录 {!r} 失败。</translation>
    </message>
    <message>
        <location filename="../../service/daemon.py" line="56"/>
        <source>Daemon started on {!r}, listening for connections.</source>
        <translation>守护进程已在 {!r} 启动，正在监听连接。</translation>
    </message>
    <message>
        <location filename="../../service/daemon.py" line="75"/>
        <source>Another instance of this application is already running.</source>
        <translation>该应用的另一个实例已在运行。</translation>
    </message>
    <message>
        <location filename="../../service/daemon.py" line="94"/>
        <source>Daemon exiting on request.</source>
        <translation>守护进程收到退出请求，正在退出。</translation>
    </message>
    <message>
        <location filename="../../service/daemon.py" line="101"/>
        <source>Daemon requesting main window to show.</source>
        <translation>守护进程正在请求显示主窗口。</translation>
    </message>
    <message>
        <location filename="../../service/daemon.py" line="105"/>
        <source>Daemon received unknown command: %r.</source>
        <translation>守护进程收到未知指令：%r。</translation>
    </message>
</context>
<context>
    <name>Logger</name>
    <message>
        <location filename="../../service/logger.py" line="79"/>
        <source>Failed to create logs directory: {}</source>
        <translation>创建日志目录失败：{}</translation>
    </message>
</context>
<context>
    <name>Splitter</name>
    <message>
        <location filename="../../service/splitter.py" line="42"/>
        <source>Previous shutdown cleanup is incomplete; retrying cleanup</source>
        <translation>上次关闭时未完成清理，正在重试</translation>
    </message>
    <message>
        <location filename="../../service/splitter.py" line="66"/>
        <source>Splitting started (source=%r, left=%r, right=%r, volume=%r, left_latency_ms=%s, right_latency_ms=%s).</source>
        <translation>音频分流已启动（输入源=%r，左声道=%r，右声道=%r，音量监测=%r，左声道延迟=%sms，右声道延迟=%sms）。</translation>
    </message>
    <message>
        <location filename="../../service/splitter.py" line="105"/>
        <source>Failed to clean up the audio thread</source>
        <translation>清理音频线程失败</translation>
    </message>
    <message>
        <location filename="../../service/splitter.py" line="118"/>
        <source>Splitting stopped.</source>
        <translation>音频分流已停止。</translation>
    </message>
</context>
<context>
    <name>StartupManager</name>
    <message>
        <location filename="../../service/startup_manager/linux.py" line="62"/>
        <source>Updating outdated startup entry %r.</source>
        <translation>正在更新过期的开机自启项 %r。</translation>
    </message>
    <message>
        <location filename="../../service/startup_manager/linux.py" line="90"/>
        <location filename="../../service/startup_manager/windows.py" line="47"/>
        <source>Enabled launch on startup (%r).</source>
        <translation>已启用开机自启（%r）。</translation>
    </message>
    <message>
        <location filename="../../service/startup_manager/linux.py" line="96"/>
        <location filename="../../service/startup_manager/windows.py" line="51"/>
        <source>Disabled launch on startup.</source>
        <translation>已禁用开机自启。</translation>
    </message>
    <message>
        <location filename="../../service/startup_manager/windows.py" line="31"/>
        <source>Updated startup command to %r.</source>
        <translation>已将开机自启命令更新为 %r。</translation>
    </message>
</context>
<context>
    <name>Stereo</name>
    <message>
        <location filename="../../core/linux/stereo.py" line="127"/>
        <location filename="../../core/windows/stereo.py" line="106"/>
        <source>No left channel output selected</source>
        <translation>未选择左声道输出设备</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="129"/>
        <location filename="../../core/windows/stereo.py" line="108"/>
        <source>No right channel output selected</source>
        <translation>未选择右声道输出设备</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="131"/>
        <location filename="../../core/windows/stereo.py" line="121"/>
        <source>No audio input source selected</source>
        <translation>未选择音频输入源</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="134"/>
        <location filename="../../core/windows/stereo.py" line="92"/>
        <source>Left and right channel outputs cannot use the same device</source>
        <translation>左右声道不能使用同一台输出设备</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="283"/>
        <location filename="../../core/windows/stereo.py" line="261"/>
        <source>Stereo configured: source=%s, left=%s, right=%s, output_buffer_time_ms=%d, targets=(%d, %d).</source>
        <translation>立体声分流已配置：输入源=%s，左声道=%s，右声道=%s，输出缓冲时长=%dms，目标缓冲=(%d, %d)。</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="412"/>
        <location filename="../../core/windows/stereo.py" line="386"/>
        <source>Failed to start audio sink on device &apos;%s&apos;.</source>
        <translation>无法在设备“%s”上启动音频输出。</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="430"/>
        <location filename="../../core/windows/stereo.py" line="404"/>
        <source>Stereo streams started: capacities=(%d, %d).</source>
        <translation>立体声分流音频流已启动：缓冲容量=(%d, %d)。</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="485"/>
        <location filename="../../core/windows/stereo.py" line="459"/>
        <source>Capture overflow, samples discarded.</source>
        <translation>采集缓冲区溢出，已丢弃部分采样数据。</translation>
    </message>
    <message>
        <location filename="../../core/linux/stereo.py" line="487"/>
        <location filename="../../core/windows/stereo.py" line="461"/>
        <source>Capture underflow, silence inserted.</source>
        <translation>采集缓冲区数据不足，已填充静音。</translation>
    </message>
</context>
<context>
    <name>VolumeController</name>
    <message>
        <location filename="../../core/linux/volume_controller.py" line="141"/>
        <location filename="../../core/windows/volume_controller.py" line="130"/>
        <source>Volume control device %r is no longer active.</source>
        <translation>音量控制设备 %r 已离线或不再活跃。</translation>
    </message>
    <message>
        <location filename="../../core/linux/volume_controller.py" line="146"/>
        <location filename="../../core/windows/volume_controller.py" line="81"/>
        <source>Volume control device %r not found.</source>
        <translation>未找到音量控制设备 %r。</translation>
    </message>
    <message>
        <location filename="../../core/linux/volume_controller.py" line="153"/>
        <source>Volume controller bound to device %r (sink=%r).</source>
        <translation>音量控制器已绑定到设备 %r（sink=%r）。</translation>
    </message>
    <message>
        <location filename="../../core/windows/volume_controller.py" line="64"/>
        <location filename="../../core/windows/volume_controller.py" line="140"/>
        <location filename="../../core/windows/volume_controller.py" line="155"/>
        <location filename="../../core/windows/volume_controller.py" line="174"/>
        <source>Failed to unregister volume callback: %s</source>
        <translation>注销音量回调失败：%s</translation>
    </message>
    <message>
        <location filename="../../core/windows/volume_controller.py" line="93"/>
        <source>Volume controller bound to device %r.</source>
        <translation>音量控制器已绑定到设备 %r。</translation>
    </message>
    <message>
        <location filename="../../core/windows/volume_controller.py" line="146"/>
        <source>Lost volume control device %r due to COM error: %s</source>
        <translation>由于 COM 错误，已失去音量控制设备 %r：%s</translation>
    </message>
</context>
<context>
    <name>VolumeMonitor</name>
    <message>
        <location filename="../../core/linux/volume_monitor.py" line="64"/>
        <location filename="../../core/linux/volume_monitor.py" line="111"/>
        <location filename="../../core/linux/volume_monitor.py" line="167"/>
        <location filename="../../core/windows/volume_monitor.py" line="77"/>
        <source>Failed to find audio device for volume monitoring</source>
        <translation>找不到用于监测音量的音频设备</translation>
    </message>
    <message>
        <location filename="../../core/linux/volume_monitor.py" line="179"/>
        <location filename="../../core/windows/volume_monitor.py" line="101"/>
        <source>Volume monitor started (initial gain=%.4f).</source>
        <translation>音量监测已启动（初始增益=%.4f）。</translation>
    </message>
</context>
<context>
    <name>_Thread</name>
    <message>
        <location filename="../../service/splitter.py" line="151"/>
        <source>MMCSS registration failed (Windows error %s: %s); the thread will run at normal priority</source>
        <translation>注册 MMCSS 失败（Windows 错误 %s：%s），线程将以普通优先级运行</translation>
    </message>
</context>
<context>
    <name>main</name>
    <message>
        <location filename="../main.qml" line="121"/>
        <source>Language changed to %1.</source>
        <translation>语言已切换为 %1。</translation>
    </message>
    <message>
        <location filename="../main.qml" line="143"/>
        <source>Language:</source>
        <translation>语言：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="200"/>
        <source>Launch on startup</source>
        <translation>开机自启</translation>
    </message>
    <message>
        <location filename="../main.qml" line="210"/>
        <source>Loopback</source>
        <translation>音频回环</translation>
    </message>
    <message>
        <location filename="../main.qml" line="249"/>
        <source>Audio input source selected:</source>
        <translation>已选择音频输入源：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="249"/>
        <source>No Audio input source selected:</source>
        <translation>未选择音频输入源：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="276"/>
        <source>Volume monitor</source>
        <translation>音量监测</translation>
    </message>
    <message>
        <location filename="../main.qml" line="305"/>
        <source>Right channel latency(ms):</source>
        <translation>右声道延迟（毫秒）：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="331"/>
        <source>Left channel latency(ms):</source>
        <translation>左声道延迟（毫秒）：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="357"/>
        <source>Start Splitting</source>
        <translation>开始分流</translation>
    </message>
    <message>
        <location filename="../main.qml" line="372"/>
        <source>Stop Splitting</source>
        <translation>停止分流</translation>
    </message>
    <message>
        <location filename="../main.qml" line="421"/>
        <source>Select left channel device:</source>
        <translation>选择左声道输出设备：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="429"/>
        <source>Select right channel device:</source>
        <translation>选择右声道输出设备：</translation>
    </message>
    <message>
        <location filename="../main.qml" line="444"/>
        <source>Are you sure you want to quit?</source>
        <translation>确定要退出吗？</translation>
    </message>
    <message>
        <location filename="../main.qml" line="451"/>
        <source>Hide to tray instead of exiting</source>
        <translation>隐藏到系统托盘而不退出</translation>
    </message>
    <message>
        <location filename="../main.qml" line="469"/>
        <source>Show main window</source>
        <translation>显示主窗口</translation>
    </message>
    <message>
        <location filename="../main.qml" line="479"/>
        <source>Hide to tray</source>
        <translation>隐藏到系统托盘</translation>
    </message>
    <message>
        <location filename="../main.qml" line="505"/>
        <source>Quit %1</source>
        <translation>退出 %1</translation>
    </message>
    <message>
        <location filename="../../__init__.py" line="48"/>
        <source>Failed to load QML root object.</source>
        <translation>加载 QML 根对象失败。</translation>
    </message>
    <message>
        <location filename="../../__init__.py" line="67"/>
        <source>Application exited normally.</source>
        <translation>应用程序已正常退出。</translation>
    </message>
    <message>
        <location filename="../../__init__.py" line="71"/>
        <source>Application exited with code %d.</source>
        <translation>应用程序异常退出，退出码为 %d。</translation>
    </message>
</context>
</TS>
