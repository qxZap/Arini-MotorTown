import sys,time; sys.argv=["sess.py","plan"]
import sess as S; N=S.N
for k,t in (("wok","-2114365 -1273241 -21757"),("shops","-2336690 -1485900 -21700"),("explorer","-2337130 -1482480 -21750"),("dasa","-812030 1199708 -21800")):
    assert N.running(); S.chat_line("#tp "+t); time.sleep(16); N.shot("mpc_"+k)
