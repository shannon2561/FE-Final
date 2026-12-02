import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teacher_lib as T
print("BONES", [b.name for b in T.arm_ob.pose.bones if "upperarm01" in b.name or "lowerarm01" in b.name])
