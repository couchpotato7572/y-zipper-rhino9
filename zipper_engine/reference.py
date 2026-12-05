"""Only real, explicitly identified original-design masters may enter production.

There is intentionally no generic triangular-tooth/box fallback.
"""
import json
from dataclasses import dataclass
from .topology import Surface,inspect


@dataclass
class ReferenceAssembly:
    length: float
    pitch: float
    surfaces: list
    provenance: dict

    @classmethod
    def load(cls,path):
        with open(path,encoding="utf-8") as f:data=json.load(f)
        if data.get("schema")!="original-mit-yzip-reference-v1":
            raise ValueError("Not an original MIT reference assembly")
        surfaces=[Surface(p["component"],[tuple(v) for v in p["vertices"]],
                          [tuple(f) for f in p["triangles"]],tooth_ids=p["tooth_ids"]) for p in data["surfaces"]]
        return cls(data["length"],data["pitch"],surfaces,data["provenance"])

    def validate(self,tolerance):
        if self.provenance.get("design")!="original-mit-yzip" or not self.provenance.get("source_sha256"):
            raise ValueError("Original-design master provenance required; no placeholder geometry accepted")
        if len(self.surfaces)!=3 or len({s.component for s in self.surfaces})!=3:
            raise ValueError("Reference must contain exactly three identified zipper components")
        if self.length<=0 or self.pitch<=0 or abs(round(self.length/self.pitch)*self.pitch-self.length)>tolerance:
            raise ValueError("Reference length must be an integral number of physical tooth pitches")
        for surface in self.surfaces:
            report=inspect(surface,tolerance,closed=True)
            if not report["valid"] or report["components"]!=1:
                raise ValueError("Reference component {} is not one connected manifold shell: {}".format(surface.component,report))
            if any(v[0]<-tolerance or v[0]>self.length+tolerance for v in surface.vertices):
                raise ValueError("Master outside [0,length]; align its selected axis and endpoints")
            if any(type(t) is not int or not 0<=t<round(self.length/self.pitch) for t in surface.tooth_ids):
                raise ValueError("Every reference face requires a stable tooth/cell identifier")
