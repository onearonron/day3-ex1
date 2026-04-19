"""
Arduino Relay Controller - Python 중계 프로그램
시리얼 통신으로 아두이노를 제어합니다.

사용법:
    from arduino_relay import ArduinoRelay

    relay = ArduinoRelay("COM3")      # Windows
    relay = ArduinoRelay("/dev/ttyUSB0")  # Linux

    relay.pin_mode(13, "output")
    relay.digital_write(13, True)
    val = relay.analog_read(0)
    relay.close()
"""

import time
from typing import Optional

import serial
import serial.tools.list_ports


class ArduinoError(Exception):
    pass


class ArduinoRelay:
    COMMAND_TIMEOUT = 2.0
    CONNECT_TIMEOUT = 5.0

    def __init__(self, port: Optional[str] = None, baudrate: int = 9600):
        if port is None:
            port = self._auto_detect()
            if port is None:
                ports = self.list_ports()
                raise ArduinoError(
                    f"아두이노를 자동 감지하지 못했습니다. 연결된 포트: {ports}"
                )

        self.port = port
        self.baudrate = baudrate
        self._serial: Optional[serial.Serial] = None
        self._connect()

    def _auto_detect(self) -> Optional[str]:
        for info in serial.tools.list_ports.comports():
            desc = (info.description or "").lower()
            mfg = (info.manufacturer or "").lower()
            if "arduino" in desc or "arduino" in mfg:
                return info.device
        return None

    def _connect(self):
        try:
            self._serial = serial.Serial(
                self.port, self.baudrate, timeout=self.COMMAND_TIMEOUT
            )
        except serial.SerialException as e:
            raise ArduinoError(f"포트 연결 실패 ({self.port}): {e}")

        # 아두이노 리셋 대기
        time.sleep(2)
        self._serial.reset_input_buffer()

        # READY 신호 확인
        deadline = time.time() + self.CONNECT_TIMEOUT
        while time.time() < deadline:
            if self._serial.in_waiting:
                line = self._serial.readline().decode("utf-8", errors="ignore").strip()
                if line == "READY":
                    return
            time.sleep(0.1)

        raise ArduinoError("아두이노 READY 신호를 받지 못했습니다.")

    def _send(self, command: str) -> str:
        if not self._serial or not self._serial.is_open:
            raise ArduinoError("시리얼 연결이 닫혀 있습니다.")

        self._serial.reset_input_buffer()
        self._serial.write((command + "\n").encode("utf-8"))

        deadline = time.time() + self.COMMAND_TIMEOUT
        while time.time() < deadline:
            if self._serial.in_waiting:
                line = self._serial.readline().decode("utf-8", errors="ignore").strip()
                if line:
                    return line
            time.sleep(0.01)

        raise ArduinoError(f"응답 시간 초과: {command}")

    def _send_and_expect_ok(self, command: str):
        resp = self._send(command)
        if resp.startswith("E:"):
            raise ArduinoError(f"명령 실패: {resp}")
        if resp != "OK":
            raise ArduinoError(f"예상치 못한 응답: {resp}")

    # --- 공개 API ---

    def pin_mode(self, pin: int, mode: str):
        """핀 모드 설정. mode: 'input', 'output', 'input_pullup'"""
        mode_map = {"input": "I", "output": "O", "input_pullup": "P"}
        m = mode_map.get(mode.lower())
        if m is None:
            raise ValueError(f"잘못된 모드: {mode}. 'input', 'output', 'input_pullup' 사용")
        self._send_and_expect_ok(f"M:{pin}:{m}")

    def digital_write(self, pin: int, value: bool):
        """디지털 핀에 HIGH/LOW 출력"""
        self._send_and_expect_ok(f"D:{pin}:{1 if value else 0}")

    def analog_write(self, pin: int, value: int):
        """아날로그(PWM) 출력. value: 0~255"""
        if not 0 <= value <= 255:
            raise ValueError("아날로그 값은 0~255 범위여야 합니다.")
        self._send_and_expect_ok(f"A:{pin}:{value}")

    def digital_read(self, pin: int) -> bool:
        """디지털 핀 읽기"""
        resp = self._send(f"R:{pin}:D")
        if resp.startswith("V:"):
            return int(resp[2:]) == 1
        raise ArduinoError(f"읽기 실패: {resp}")

    def analog_read(self, pin: int) -> int:
        """아날로그 핀 읽기 (0~1023)"""
        resp = self._send(f"R:{pin}:A")
        if resp.startswith("V:"):
            return int(resp[2:])
        raise ArduinoError(f"읽기 실패: {resp}")

    def servo_write(self, pin: int, angle: int):
        """서보모터 각도 제어. angle: 0~180"""
        if not 0 <= angle <= 180:
            raise ValueError("서보 각도는 0~180 범위여야 합니다.")
        self._send_and_expect_ok(f"S:{pin}:{angle}")

    def pulse_in(self, pin: int, value: bool = True, timeout_us: int = 1000000) -> int:
        """펄스 폭 측정 (마이크로초)"""
        resp = self._send(f"P:{pin}:{timeout_us}:{1 if value else 0}")
        if resp.startswith("V:"):
            return int(resp[2:])
        raise ArduinoError(f"펄스 읽기 실패: {resp}")

    def close(self):
        """연결 종료"""
        if self._serial and self._serial.is_open:
            self._serial.close()

    @staticmethod
    def list_ports() -> list[str]:
        """사용 가능한 시리얼 포트 목록 반환"""
        return [info.device for info in serial.tools.list_ports.comports()]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def __repr__(self):
        return f"ArduinoRelay(port={self.port!r}, baudrate={self.baudrate})"
