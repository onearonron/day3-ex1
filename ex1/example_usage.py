"""
Arduino Relay 사용 예제
LED 깜빡이기 + 아날로그 센서 읽기 + 서보모터 제어
"""

import time
from arduino_relay import ArduinoRelay


def blink_led(relay: ArduinoRelay, pin: int, count: int = 3):
    """LED 깜빡이기 예제"""
    print(f"LED (핀 {pin}) {count}회 깜빡임")
    relay.pin_mode(pin, "output")
    for i in range(count):
        relay.digital_write(pin, True)
        time.sleep(0.5)
        relay.digital_write(pin, False)
        time.sleep(0.5)
    print("LED 깜빡임 완료")


def read_sensor(relay: ArduinoRelay, pin: int, count: int = 5):
    """아날로그 센서 읽기 예제"""
    print(f"아날로그 핀 {pin}에서 {count}회 읽기")
    for i in range(count):
        value = relay.analog_read(pin)
        print(f"  읽기 {i+1}: {value} (0~1023)")
        time.sleep(0.5)


def sweep_servo(relay: ArduinoRelay, pin: int):
    """서보모터 스윕 예제"""
    print(f"서보모터 (핀 {pin}) 스윕")
    for angle in range(0, 181, 30):
        relay.servo_write(pin, angle)
        print(f"  각도: {angle}°")
        time.sleep(0.3)
    relay.servo_write(pin, 90)
    print("서보 90° 복귀")


def main():
    print("=== Arduino Relay 예제 ===")
    print(f"사용 가능한 포트: {ArduinoRelay.list_ports()}")
    print()

    # 자동 감지 실패 시 포트 직접 지정: ArduinoRelay("COM3")
    with ArduinoRelay() as relay:
        print(f"연결됨: {relay}")
        print()

        blink_led(relay, pin=13, count=3)
        print()

        read_sensor(relay, pin=0, count=5)
        print()

        sweep_servo(relay, pin=9)

    print("\n연결 종료")


if __name__ == "__main__":
    main()
