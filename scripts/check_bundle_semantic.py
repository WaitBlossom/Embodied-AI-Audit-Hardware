#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "/home/lr/ProjectLab/lab7")
sys.path.insert(0, "/home/lr/ProjectLab/lab8")
import tools
from semantic_state import SemanticState

B = "/home/lr/ProjectLab/lab10_11_交付数据/data/realcar_v1"
print(tools.build_world_state(B + "/semantic_map.json"))
print("----")
sm = SemanticState.from_file(B + "/semantic_map.json")
print("labels:", sm.labels())
print("fresh:", [(l, sm.has_fresh(l)) for l in sm.labels()])
print("黄色小黄人 pos:", sm.position("黄色小黄人"))
