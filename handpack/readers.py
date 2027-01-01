"""Receive-side integration for an already commissioned local interface.
Nothing opens on import. No motor enable, zeroing, mode change, DDS publication or CAN transmission.
The unit-specific reader is called by the gateway on the corresponding cartridge.
"""

from .hplink import *
import socket, struct


def can_sample(raw):
    require(type(raw) is bytes and len(raw) == 16, "SocketCAN classic frame")
    can_id, dlc, payload = struct.unpack("=IB3x8s", raw)
    require(dlc == 8 and can_id == 0x2A8, "only the default standard data frame")
    return piper_feedback(can_id, payload)


def read_agx(interface="can0", timeout=1.0):
    """Linux CAN RAW. Use an isolated bus with the expected controller already configured.
    The interface driver (not this socket) determines ACK / listen-only behavior.
    """
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as bus:
        bus.settimeout(timeout)
        bus.setsockopt(
            socket.SOL_CAN_RAW,
            socket.CAN_RAW_FILTER,
            struct.pack("=II", 0x2A8, 0xE00007FF),
        )
        bus.bind((interface,))
        return can_sample(bus.recv(72))


def read_dex(subscriber=None, timeout=1.0):
    """Requires a locally provisioned right-hand dex3_server and an initialized SDK2 channel factory.
    To isolate it from the HPLink NIC, use a dedicated local DDS interface or network namespace.
    """
    own = subscriber is None
    if own:
        from unitree_sdk2py.core.channel import ChannelSubscriber
        from unitree_sdk2py.idl.unitree_hg.msg.dds_ import HandState_

        subscriber = ChannelSubscriber(STATE_TOPIC, HandState_)
        subscriber.Init()
    try:
        s = subscriber.Read(timeout)
        if s is None:
            raise TimeoutError("Dex3 state")
        return dex_feedback(STATE_TOPIC, s)
    finally:
        if own:
            subscriber.Close()


def read_wave(wave, *, expected_serial, identify_device):
    """Use a deployed W01 SDK object. Supply a version-specific metadata decoder instead
    of assuming undocumented JSON field names. Decoder returns (serial, 'right'/'left').
    """
    require(
        type(expected_serial) is str and bool(expected_serial.strip()),
        "W01 serial required",
    )
    require(wave.is_hand_ready(), "W01 not ready")
    serial, side = identify_device(wave.get_device_info())
    require(serial == expected_serial and side == "right", "unexpected W01")
    return wave_feedback(wave.get_joint_position_rad(), side=side)


def serve_one(sock, adapter, reader, sense):
    """Handle one HPLink request on a socket established by the integrator.
    No listener is created. A service supervisor must enforce read deadlines. A second
    guard reading after acquisition invalidates the state if the latch changed mid-read.
    """
    msg = recv(sock)

    def check():
        # A generation is allocated by hardware supervision at each insertion.
        generation, locked, ohm = sense()
        if not (
            generation == adapter.generation
            and locked is True
            and identify(ohm) == adapter.k
        ):
            adapter.closed = True
            raise ValueError("docking changed")
        return ohm

    check()
    require(not adapter.closed, "closed")
    require(
        msg.get("op") in ("describe", "read", "preview")
        and msg.get("tool") == adapter.k
        and msg.get("generation") == adapter.generation,
        "request mismatch",
    )
    measurement = None if msg["op"] == "describe" else reader()
    ohm = check()
    reply = adapter.handle(msg, measurement=measurement, ohm=ohm)
    sock.sendall(pack(reply))
    return reply
