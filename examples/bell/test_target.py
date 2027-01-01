# Extra independent checks; both exercise scripts have executed in this VM.
# Measurements are synthetic, and compile_timeline must not enqueue anything.
assert distribution("Bell","Z")==([1,0,0,1],2)
assert distribution("Bell","X")==([4,0,0,4],8)
assert distribution("Miscela","Z")==([1,0,0,1],2)
assert distribution("Miscela","X")==([2,2,2,2],8)
assert rtio_count()==149
assert fault_status()==1
print("BELL217_TARGET_ASSERTIONS_PASS")
result(2171)
