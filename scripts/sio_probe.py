import sys, time
try:
    import socketio
except Exception as e:
    print('no socketio client lib:', e); sys.exit(0)

sio = socketio.Client()
got = {}
@sio.event
def connect():
    print('connected')
def mk(name):
    def h(data):
        got[name] = got.get(name, 0) + 1
        if got[name] <= 2:
            if name == 'map' and isinstance(data, dict):
                print('map keys:', list(data.keys()), 'w/h/res', data.get('width'), data.get('height'), data.get('resolution'), 'origin', data.get('origin'), 'data_len', len(data.get('data', '')))
            elif name == 'scan' and isinstance(data, dict):
                print('scan keys:', list(data.keys()), 'ranges', len(data.get('ranges', [])))
            else:
                print(name, 'sample keys:', list(data.keys()) if isinstance(data, dict) else type(data))
    return h
for k in ('map', 'scan', 'pose', 'image', 'health', 'detections'):
    sio.on(k, mk(k))
try:
    sio.connect('http://127.0.0.1:5000', transports=['websocket'])
except Exception as e:
    print('websocket connect failed:', e)
    try:
        sio.connect('http://127.0.0.1:5000')
    except Exception as e2:
        print('polling connect failed:', e2); sys.exit(0)
time.sleep(6)
print('counts:', got)
sio.disconnect()
