from collections.abc import Callable, Mapping
from functools import wraps
from logging import Logger, getLogger
from os import environ
from types import MappingProxyType
from typing import (
    Concatenate,
    NamedTuple,
    cast,
    override,
)

from av import AudioFormat, AudioFrame, AudioLayout
from av.filter import Graph
from av.filter.context import FilterContext
from av.rational import AVRational
from pyaudio import (
    PyAudio,
    Stream,
    paALSA,
    paContinue,
    paFloat32,
    paInputOverflow,
    paInputUnderflow,
    paInt16,
    paInt32,
    paJACK,
    paUInt8,
)
from PySide6.QtCore import (
    QIODevice,
    QMutex,
    QObject,
    QSettings,
    Signal,
    Slot,
)
from PySide6.QtMultimedia import QAudioDevice, QAudioFormat, QAudioSink, QMediaDevices

_logger: Logger = getLogger(name=__name__)


class Stereo(QObject):
    finished = Signal()
    _ready_read = Signal(object, int, int)
    volume = Signal(float)

    class _Format(NamedTuple):
        rate: int
        format: AudioFormat
        layout: AudioLayout
        channels: int
        bpf: int
        pa_format: int

    _pa_format: MappingProxyType[QAudioFormat.SampleFormat, int] = MappingProxyType(
        mapping={
            QAudioFormat.SampleFormat.Float: paFloat32,
            QAudioFormat.SampleFormat.Int16: paInt16,
            QAudioFormat.SampleFormat.Int32: paInt32,
            QAudioFormat.SampleFormat.UInt8: paUInt8,
        }
    )

    class _PyAudio(PyAudio):
        @override
        def __init__(self) -> None:
            super().__init__()
            self.open_q_audio_device = Stereo._pyaudio_open(self.open)

    @staticmethod
    def _handler(
        fmt: QAudioFormat,
        /,
    ) -> Stereo._Format:
        rate: int = fmt.sampleRate()
        sample_format: QAudioFormat.SampleFormat = fmt.sampleFormat()
        format: AudioFormat = AudioFormat(
            name=sample_format.name.replace("UInt", "u")
            .replace("Int", "s")
            .replace("Float", "flt")
        )
        layout: AudioLayout = AudioLayout(
            layout=fmt.channelConfig()
            .name.removeprefix("ChannelConfig")
            .removeprefix("Surround")
            .replace("Dot", ".")
            .lower()
        )
        channels: int = fmt.channelCount()
        bpf: int = fmt.bytesPerFrame()
        pa_format: int = Stereo._pa_format[sample_format]
        return Stereo._Format(rate, format, layout, channels, bpf, pa_format)

    @override
    def __init__(
        self, /, parent: QObject | None = None, *, objectName: str | None = None
    ) -> None:
        try:
            super().__init__(parent, objectName=objectName)
            self._mutex = QMutex()
            self._settings = QSettings(parent=self)
            self._left_device: QAudioDevice | None = next(
                (
                    device
                    for device in QMediaDevices.audioOutputs()
                    if device.description() == self._settings.value("left")
                ),
                None,
            )
            self._right_device: QAudioDevice | None = next(
                (
                    device
                    for device in QMediaDevices.audioOutputs()
                    if device.description() == self._settings.value("right")
                ),
                None,
            )
            self._source_device: QAudioDevice | None = next(
                (
                    device
                    for device in QMediaDevices.audioOutputs()
                    if device.description() == self._settings.value("source")
                ),
                None,
            )
            if self._left_device is None:
                raise RuntimeError(self.tr("No left channel output selected"))
            if self._right_device is None:
                raise RuntimeError(self.tr("No right channel output selected"))
            if self._source_device is None:
                raise RuntimeError(self.tr("No audio input source selected"))
            if self._left_device == self._right_device:
                raise RuntimeError(
                    self.tr("Left and right channel outputs cannot use the same device")
                )
            self._pyaudio = Stereo._PyAudio()
            jack_index: str | int = self._pyaudio.get_host_api_info_by_type(
                host_api_type=paJACK
            )["index"]
            alsa_index: str | int = self._pyaudio.get_host_api_info_by_type(
                host_api_type=paALSA
            )["index"]
            source_name: str = self._source_device.description().translate(
                str.maketrans(" ()[].:*$", "_" * 9)
            )
            source_format: QAudioFormat = self._source_device.preferredFormat()
            for i in range(self._pyaudio.get_device_count()):
                device_info: Mapping[str, str | int | float] = (
                    self._pyaudio.get_device_info_by_index(device_index=i)
                )
                if (
                    device_info["hostApi"] == jack_index
                    and device_info["name"] == source_name
                ):
                    self._source_index: int = i
                    source_format.setSampleRate(int(device_info["defaultSampleRate"]))
                    continue
                if (
                    device_info["hostApi"] == alsa_index
                    and device_info["name"] == "pipewire"
                    and int(device_info["maxOutputChannels"]) > 0
                ):
                    self._output_index: int = i
            self._source_fmt: Stereo._Format = self._handler(source_format)
            self._left_fmt: Stereo._Format = self._handler(
                self._left_device.preferredFormat()
            )
            self._right_fmt: Stereo._Format = self._handler(
                self._right_device.preferredFormat()
            )
            self._pts = 0
            self._debts: list[float] = [0.0, 0.0]
            self._output_buffer_time_ms = 0
            for device, fmt in zip(
                (self._left_device, self._right_device),
                (self._left_fmt, self._right_fmt),
            ):
                stream: Stream = self._pyaudio.open_q_audio_device(
                    device,
                    format=fmt.pa_format,
                    channels=fmt.channels,
                    rate=fmt.rate,
                    output=True,
                    output_device_index=self._output_index,
                    frames_per_buffer=0,
                )
                try:
                    buffer_time_ms: int = (
                        stream.get_write_available() * 1000 + fmt.rate * 2 - 1
                    ) // (fmt.rate * 2)
                finally:
                    stream.stop_stream()
                    stream.close()
                self._output_buffer_time_ms: int = max(
                    self._output_buffer_time_ms,
                    buffer_time_ms,
                )
            self._left_target: int = (
                self._left_fmt.rate
                * (
                    self._settings.value("left_latency_ms")
                    + self._output_buffer_time_ms
                )
                // 1000
            )
            self._right_target: int = (
                self._right_fmt.rate
                * (
                    self._settings.value("right_latency_ms")
                    + self._output_buffer_time_ms
                )
                // 1000
            )
            self._ready_read.connect(self._on_ready_read)
            graph: Graph = Graph()
            self._input: FilterContext = graph.add_abuffer(
                sample_rate=self._source_fmt.rate,
                format=self._source_fmt.format,
                layout=self._source_fmt.layout,
                time_base=AVRational(num=1, den=self._source_fmt.rate),
            )
            mix: FilterContext = graph.add(
                filter="aformat",
                sample_rates=str(object=self._source_fmt.rate),
                sample_fmts=self._source_fmt.format.planar.name,
                channel_layouts="stereo",
            )
            splitter: FilterContext = graph.add(
                filter="channelsplit", args="channel_layout=stereo"
            )
            self._input.link_to(input_=mix)
            mix.link_to(input_=splitter)
            self._left_sink: FilterContext = graph.add(filter="abuffersink")
            self._right_sink: FilterContext = graph.add(filter="abuffersink")
            self._pts_filters: list[FilterContext] = []
            for index, (fmt, sink, target) in enumerate(
                iterable=zip(
                    (self._left_fmt, self._right_fmt),
                    (self._left_sink, self._right_sink),
                    (
                        self._left_target,
                        self._right_target,
                    ),
                )
            ):
                pts: FilterContext = graph.add(filter="asetpts", expr="PTS")
                resample: FilterContext = graph.add(
                    filter="aresample",
                    args=(
                        "ichl=mono:first_pts=0:min_hard_comp="
                        f"{target / fmt.rate / 2}"
                        ":async="
                        f"{target * self._source_fmt.rate / fmt.rate}"
                    ),
                )
                delay: FilterContext = graph.add(
                    filter="adelay",
                    delays=f"{target}S",
                    all="1",
                )
                format: FilterContext = graph.add(
                    filter="aformat",
                    sample_rates=str(object=fmt.rate),
                    sample_fmts=fmt.format.name,
                    channel_layouts=fmt.layout.name,
                )
                splitter.link_to(input_=pts, output_idx=index, input_idx=0)
                pts.link_to(input_=resample)
                self._pts_filters.append(pts)
                volume: FilterContext = graph.add(filter="volume")
                resample.link_to(input_=delay)
                delay.link_to(input_=volume)
                volume.link_to(input_=format)
                format.link_to(input_=sink)
                self.volume.connect(
                    lambda gain, volume=volume: volume.process_command(
                        cmd="volume", arg=str(object=gain)
                    )
                )
            graph.configure()
            _logger.info(
                self.tr(
                    "Stereo configured: source=%s, left=%s, right=%s, "
                    "output_buffer_time_ms=%d, targets=(%d, %d)."
                ),
                self._source_fmt,
                self._left_fmt,
                self._right_fmt,
                self._output_buffer_time_ms,
                self._left_target,
                self._right_target,
            )
        except BaseException:
            self.stop()
            raise

    @Slot()
    def stop(
        self,
        /,
    ) -> None:
        is_running: bool = not self._mutex.try_lock()
        try:
            try:
                if hasattr(self, "_sink"):
                    self._sink.stop()
                    del self._sink
                if hasattr(self, "_sink_io"):
                    del self._sink_io
                try:
                    if hasattr(self, "_source_stream"):
                        self._source_stream.stop_stream()
                        self._source_stream.close()
                        del self._source_stream
                finally:
                    try:
                        if hasattr(self, "_left_stream"):
                            self._left_stream.stop_stream()
                            self._left_stream.close()
                            del self._left_stream
                    finally:
                        if hasattr(self, "_right_stream"):
                            self._right_stream.stop_stream()
                            self._right_stream.close()
                            del self._right_stream
            finally:
                if hasattr(self, "_pyaudio"):
                    self._pyaudio.terminate()
                    del self._pyaudio
        finally:
            self._mutex.unlock()
            if is_running:
                if not self.thread().isMainThread():
                    self.thread().quit()
                self.finished.emit()

    @Slot()
    def start(
        self,
        /,
    ) -> None:
        try:
            if not self._mutex.try_lock():
                return
            if not hasattr(self, "_pyaudio"):
                self._pyaudio = Stereo._PyAudio()
            assert self._source_device is not None
            assert self._left_device is not None
            assert self._right_device is not None
            self._left_stream: Stream = self._pyaudio.open_q_audio_device(
                self._left_device,
                format=self._left_fmt.pa_format,
                channels=self._left_fmt.channels,
                rate=self._left_fmt.rate,
                output=True,
                output_device_index=self._output_index,
                start=False,
                frames_per_buffer=self._left_target,
            )
            self._right_stream: Stream = self._pyaudio.open_q_audio_device(
                self._right_device,
                format=self._right_fmt.pa_format,
                channels=self._right_fmt.channels,
                rate=self._right_fmt.rate,
                output=True,
                output_device_index=self._output_index,
                start=False,
                frames_per_buffer=self._right_target,
            )
            self._source_stream: Stream = self._pyaudio.open(
                format=self._source_fmt.pa_format,
                channels=self._source_fmt.channels,
                rate=self._source_fmt.rate,
                input=True,
                input_device_index=self._source_index,
                start=False,
                stream_callback=lambda data, frame_count, _, status: (
                    self._ready_read.emit(data, frame_count, status),
                    None,
                    paContinue,
                )[-2:],
                frames_per_buffer=(
                    (
                        self._output_buffer_time_ms
                        + min(
                            self._settings.value("left_latency_ms"),
                            self._settings.value("right_latency_ms"),
                        )
                    )
                    * self._source_fmt.rate
                    * 2
                    + 2999
                )
                // 3000,
            )
            if self._source_device.mode() == self._source_device.Mode.Output:
                sink_device: QAudioDevice | None = self._source_device
            else:
                sink_device: QAudioDevice | None = next(
                    (
                        device
                        for device in QMediaDevices.audioOutputs()
                        if device.description() == self._settings.value("volume")
                    ),
                    None,
                )
            if sink_device is not None:
                self._sink = QAudioSink(sink_device)
                self._sink_io: QIODevice = self._sink.start()
                if self._sink_io is None:
                    _logger.warning(
                        self.tr("Failed to start audio sink on device '%s'."),
                        sink_device.description(),
                    )
                    del self._sink_io
                else:
                    self._silent_chunk: bytes = (
                        b"\x80" * self._sink.bufferSize()
                        if self._sink.format().sampleFormat()
                        == QAudioFormat.SampleFormat.UInt8
                        else bytes(self._sink.bufferSize())
                    )
                    self._sink_io.write(self._silent_chunk)
            self._left_stream.start_stream()
            self._right_stream.start_stream()
            self._source_stream.start_stream()
            self._left_capacity: int = self._left_stream.get_write_available()
            self._right_capacity: int = self._right_stream.get_write_available()
            _logger.info(
                self.tr("Stereo streams started: capacities=(%d, %d)."),
                self._left_capacity,
                self._right_capacity,
            )
        except BaseException:
            self.stop()
            raise

    @Slot(object, int, int)
    def _on_ready_read(
        self,
        data: bytes | None,
        frame_count: int,
        status: int,
    ) -> None:
        if data is None:
            return
        try:
            frame: AudioFrame = AudioFrame(
                format=self._source_fmt.format,
                layout=self._source_fmt.layout,
                samples=frame_count,
            )
            frame.sample_rate = self._source_fmt.rate
            frame.pts = self._pts
            self._pts += frame_count
            memoryview(frame.planes[0])[:] = data
            self._input.push(frame=frame)
            for index, (format, stream, sink, capacity, target) in enumerate(
                iterable=zip(
                    (self._left_fmt, self._right_fmt),
                    (self._left_stream, self._right_stream),
                    (self._left_sink, self._right_sink),
                    (self._left_capacity, self._right_capacity),
                    (self._left_target, self._right_target),
                )
            ):
                backlog: int = capacity - stream.get_write_available()
                self._debts[index] += (
                    (target - backlog) * self._source_fmt.rate / format.rate * 0.01
                )
                while True:
                    try:
                        output: AudioFrame = cast(typ=AudioFrame, val=sink.pull())
                    except BlockingIOError:
                        break
                    stream.write(
                        frames=bytes(
                            memoryview(output.planes[0])[: output.samples * format.bpf],
                        )
                    )
                self._pts_filters[index].process_command(
                    cmd="expr", arg=f"PTS+{round(number=self._debts[index])}"
                )
            if status & paInputOverflow:
                _logger.warning(msg=self.tr("Capture overflow, samples discarded."))
            if status & paInputUnderflow:
                _logger.warning(msg=self.tr("Capture underflow, silence inserted."))
            if hasattr(self, "_sink_io"):
                self._sink_io.write(self._silent_chunk)
        except BaseException:
            self.stop()
            raise

    @staticmethod
    def _pyaudio_open[**P, R](
        pyaudio_open: Callable[P, R], /
    ) -> Callable[Concatenate[QAudioDevice, P], R]:
        @wraps(wrapped=pyaudio_open)
        def wrapped(device: QAudioDevice, *args: P.args, **kwargs: P.kwargs) -> R:
            previous: str | None = environ.get(key="PIPEWIRE_NODE")
            environ["PIPEWIRE_NODE"] = bytes(device.id().data()).decode()
            try:
                return pyaudio_open(*args, **kwargs)
            finally:
                if previous is None:
                    environ.pop(key="PIPEWIRE_NODE", default=None)
                else:
                    environ["PIPEWIRE_NODE"] = previous

        return wrapped
