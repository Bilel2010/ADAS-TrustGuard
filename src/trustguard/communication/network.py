"""Only python-can VirtualBus; separate endpoint per ECU within one process."""
from uuid import uuid4
from .protocol import DBCCodec, NAMES

SENDERS=dict(zip(NAMES,('radar','camera','vehicle','aeb')))
ENDPOINTS=('radar','camera','vehicle','aeb','brake','monitor')
class VirtualNetwork:
    def __init__(self):
        import can
        self.codec=DBCCodec(); self.buses={}; self.trace=[]; self.invalid=[]
        channel='trustguard-sim-'+uuid4().hex
        try:
            for name in ENDPOINTS:
                self.buses[name]=can.Bus(interface='virtual',channel=channel,receive_own_messages=False)
        except Exception:
            self.close(); raise
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def close(self):
        for bus in self.buses.values(): bus.shutdown()
        self.buses.clear()
    def send(self,name,values):
        frame=self.codec.encode(name,values)
        self.buses[SENDERS[name]].send(frame)
    def receive(self,node):
        result=[]
        while True:
            frame=self.buses[node].recv(timeout=0)
            if frame is None: break
            try: name,values=self.codec.decode(frame)
            except ValueError as e:
                self.invalid.append((node,str(e))); continue
            result.append((name,values))
            if node=='monitor':
                self.trace.append(dict(message=name,can_id=f'0x{frame.arbitration_id:03X}',dlc=frame.dlc,payload_hex=bytes(frame.data).hex(' '),**values))
        return result
    def drain(self):
        for node in ENDPOINTS: self.receive(node)
