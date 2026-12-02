"""Synthetic classical CAN protocol. No connection to physical CAN interfaces."""
from dataclasses import dataclass
from pathlib import Path
import math
from trustguard.sensors.perception import Observation
from trustguard.simulation.dynamics import DT, MAX_SPEED, bounded

NAMES = ('RadarObservation', 'CameraObservation', 'EgoSpeed', 'BrakeRequest')
SENSOR_NAMES = dict(radar=NAMES[0], camera=NAMES[1])
STATUS = ('OK', 'OUT_OF_RANGE', 'DROPOUT')
STATES = ('INITIALIZING', 'NORMAL', 'WARNING', 'BRAKING', 'UNAVAILABLE')
MAX_TICK = 2**24-1
DBC_PATH = Path(__file__).resolve().parents[3]/'configs/can/trustguard.dbc'


def integer(value, lo, hi, name):
    if isinstance(value, bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or int(value)!=value or not lo<=value<=hi:
        raise ValueError('invalid '+name)
    return int(value)


def header(tick):
    tick=integer(tick,0,MAX_TICK,'tick')
    return {'Tick':tick,'Counter':tick%256}


def observation_signals(obs, tick):
    if not math.isclose(obs.time_s,tick*DT,abs_tol=1e-8,rel_tol=0):
        raise ValueError('observation timestamp mismatch')
    return dict(header(tick), Distance_m=obs.distance_m if obs.available else 0., Quality=obs.quality, Status=STATUS.index(obs.status))


def speed_signals(speed, tick):
    return dict(header(tick),Speed_mps=bounded(speed,0,MAX_SPEED,'speed'))


def brake_signals(decision, tick):
    if not math.isclose(decision.time_s,tick*DT,abs_tol=1e-8,rel_tol=0): raise ValueError('decision timestamp mismatch')
    return dict(header(tick),Brake_pct=bounded(decision.brake_pct,0,100,'brake'),State=STATES.index(decision.state))


def validate(name, values):
    if name not in NAMES: raise ValueError('unknown message')
    integer(values['Tick'],0,MAX_TICK,'Tick'); integer(values['Counter'],0,255,'Counter')
    if name in NAMES[:2]:
        d=bounded(values['Distance_m'],0,500,'distance'); q=bounded(values['Quality'],0,1,'quality')
        status=integer(values['Status'],0,2,'Status')
        if status and (d!=0 or q!=0): raise ValueError('invalid missing observation payload')
    elif name==NAMES[2]: bounded(values['Speed_mps'],0,16.667,'speed')
    else:
        b=bounded(values['Brake_pct'],0,100,'brake'); state=integer(values['State'],0,4,'State')
        if (state==STATES.index('BRAKING')) != (b>0): raise ValueError('inconsistent brake state')
    return values


def to_observation(name, values):
    validate(name,values)
    if name not in NAMES[:2]: raise ValueError('sensor frame required')
    status=STATUS[int(values['Status'])]
    return Observation('radar' if name==NAMES[0] else 'camera',values['Tick']*DT,values['Distance_m'] if status=='OK' else None,values['Quality'],status)


class DBCCodec:
    def __init__(self,path=DBC_PATH):
        import cantools
        self.db=cantools.database.load_file(str(path),strict=True)
        if {m.name for m in self.db.messages}!=set(NAMES): raise ValueError('unexpected DBC messages')
    def encode(self,name,values):
        import can
        validate(name,values)
        msg=self.db.get_message_by_name(name)
        return can.Message(arbitration_id=msg.frame_id,is_extended_id=False,data=msg.encode(values,strict=True),check=True)
    def decode(self,frame):
        if frame.is_extended_id or frame.is_error_frame or frame.is_remote_frame or frame.is_fd or frame.dlc!=8 or len(frame.data)!=8:
            raise ValueError('invalid classical CAN frame')
        try:
            msg=self.db.get_message_by_frame_id(frame.arbitration_id)
            # Unused bits reserved, ignored on receive. IDs are not authentication.
            values=msg.decode(frame.data,decode_choices=False)
            return msg.name,validate(msg.name,values)
        except (KeyError,ValueError) as e: raise ValueError('invalid CAN message') from e
