q=QuantumProgram(12)
order=[0,6,1,7,2,8,3,9,4,10,5,11]
for i in order:
    q.rz(i,128*(i+1))
    q.rx(i,1024+256*i)
for j in range(11,-1,-1):
    q.measure(order[j])
print("ALL12_USER")
