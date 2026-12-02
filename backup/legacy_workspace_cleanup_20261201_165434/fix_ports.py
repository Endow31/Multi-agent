import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('PORTS = {'); end=s.index('def access_dir(')
new='''PORTS = {
    # Umbilicus side (low x) -> Calot triangle (high x).  beta is the shaft
    # elevation above the bed; shaft lengths are typical laparoscopic working
    # lengths, not tuned to make a particular scope succeed.
    "U_mid":   (_port_from_roi(28.0, 0.0, 134.0), 28.0, 0.0),
    "U_left":  (_port_from_roi(25.0, -20.0, 140.0), 25.0, -20.0),
    "U_right": (_port_from_roi(30.0, 20.0, 145.0), 30.0, 20.0),
    "L_low":   (_port_from_roi(22.0, 0.0, 120.0), 22.0, 0.0),
}


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('ports final')
