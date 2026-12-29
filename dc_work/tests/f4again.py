import sys; sys.argv=["sess.py","plan"]
import time, sess as S
S.LOG=open(S.OUT+r"\f4again.txt","w",encoding="utf8"); print(S.me()); S.on_foot(); S.key("F4"); time.sleep(.4); S.shot("s2_again_1s"); time.sleep(12.6); S.shot("s2_again_14s"); S.shot("s2_again_16s")
