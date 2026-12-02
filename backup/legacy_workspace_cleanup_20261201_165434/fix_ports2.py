import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('PORTS = {'); end=s.index('def access_dir(')
new='''PORTS = {
    # The sheet is fixed at x=0 and its free edge is at high x, so the open
    # cave faces +x.  The laparoscope therefore enters from the high-x side
    # (umbilicus/patient feet side in this bed frame) and looks back along -x.
    "U_mid":   (_port_from_roi(28.0, 180.0, 210.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 196.0, 215.0), 25.0, 196.0),
    "U_right": (_port_from_roi(30.0, 164.0, 220.0), 30.0, 164.0),
    "L_low":   (_port_from_roi(22.0, 180.0, 190.0), 22.0, 180.0),
}


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('ports high-x')
