"""Deterministic paired trajectory plan; use only the existing isolated J07 simulator."""
from dataclasses import dataclass, asdict
import random
from trustguard.adas.scenarios import AEBScenario
from trustguard.fault_injection.scenarios import FaultScenario
from trustguard.fault_injection.injector import Event

KINDS=('freeze','bias','dropout','delay','synthetic_value','duplicate','excess_samples','visibility','combined')
MODES=('stationary','moving','no_closing')
SPLITS=('train','validation','test')

@dataclass(frozen=True)
class Group:
    group_id: str
    split: str
    kind: str
    mode: str
    base: dict
    events: tuple
    def scenario(self):
        return FaultScenario(self.group_id,AEBScenario.from_dict(self.base),self.events)
    def metadata(self):
        return dict(group_id=self.group_id,split=self.split,kind=self.kind,mode=self.mode,base=self.base,events=[asdict(e) for e in self.events])


def make_plan(seed=20261203,groups_per_kind=20,split_seed=8123):
    if type(seed) is not int or seed<0 or type(split_seed) is not int or split_seed<0: raise ValueError('invalid seeds')
    if type(groups_per_kind) is not int or groups_per_kind<20 or groups_per_kind>200 or groups_per_kind%20: raise ValueError('groups_per_kind must be 20..200 in multiples of 20')
    rng=random.Random(seed); splitter=random.Random(split_seed); plan=[]
    for ki,kind in enumerate(KINDS):
        ids=list(range(groups_per_kind)); splitter.shuffle(ids)
        # Stratification by planned kind; three motion modes occur in every split.
        n_train=groups_per_kind*14//20; n_val=groups_per_kind*3//20
        assignments={}
        for split,subset in zip(SPLITS,(ids[:n_train],ids[n_train:n_train+n_val],ids[n_train+n_val:])):
            for rank,j in enumerate(subset): assignments[j]=(split,MODES[(rank+ki)%3])
        for j in range(groups_per_kind):
            split,mode=assignments[j]; gid=f'g{ki:02d}_{j:03d}'
            ego=rng.randint(35,60) if mode!='no_closing' else rng.randint(15,35)
            target=0 if mode=='stationary' else rng.randint(10,min(30,ego-5)) if mode=='moving' else rng.randint(ego+5,60)
            commands=[dict(start_s=0,target_accel_mps2=0)]
            if mode=='moving' and j%2==0: commands.append(dict(start_s=rng.randint(15,30)/10,target_accel_mps2=-rng.uniform(1,3)))
            base=dict(dynamics=dict(name=gid,ego_speed_kmh=ego,target_speed_kmh=target,initial_gap_m=round(rng.uniform(38,85),3),duration_s=8,commands=commands),
                      seed=seed+ki*groups_per_kind+j,visibility=round(rng.uniform(.75,1),3),
                      radar=dict(noise_std_m=round(rng.uniform(.15,.45),3),max_range_m=120),
                      camera=dict(noise_std_m=round(rng.uniform(.4,1.1),3),max_range_m=100))
            start=rng.randint(5,14); end=start+rng.randint(12,30); sensor=rng.choice(('RadarObservation','CameraObservation'))
            # Bounded synthetic lab fixtures only; no real vehicle interface or brake-message injection.
            if kind=='combined': events=(Event('visibility','environment',start,end,.2),Event('dropout','RadarObservation',start+2,end-1))
            elif kind=='visibility': events=(Event(kind,'environment',start,end,round(rng.uniform(.1,.4),2)),)
            else:
                value={'bias':rng.choice((-1,1))*rng.uniform(3,12),'synthetic_value':rng.choice((-1,1))*rng.uniform(3,12),'delay':rng.randint(1,5),'excess_samples':rng.randint(1,3)}.get(kind,0)
                events=(Event(kind,sensor,start,end,value),)
            plan.append(Group(gid,split,kind,mode,base,events))
    return plan
