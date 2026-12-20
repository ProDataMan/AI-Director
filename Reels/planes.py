"""Versioned title placement in normalized top-left image coordinates."""


def validate(q):
    if not isinstance(q,list) or len(q)!=8 or not all(
            type(x) in (int,float) and 0<=x<=1 for x in q):
        raise ValueError('Expected eight normalized coordinates')
    p = list(zip(q[::2],q[1::2]))
    for i,b in enumerate(p):
        a,c = p[i-1],p[(i+1)%4]
        if (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])<=.0001:
            raise ValueError('Folded or collapsed surface. Check corner order')
    return q


def expand(recipe,count):
    if not isinstance(recipe,dict) or recipe.get('version')!=1 or recipe.get('fps')!=30:
        raise ValueError('Expected version 1 at 30 fps')
    keys = recipe.get('keys')
    if not isinstance(keys,list) or not keys or not 1<=count<=450:
        raise ValueError('Expected keyframes for 1–450 frames')
    result = []
    for key in keys:
        if not isinstance(key,dict):
            raise ValueError('Invalid keyframe')
        n = key.get('frame')
        q = validate(key.get('quad'))
        if type(n)!=int or not len(result)<=n<count or (not result and n!=0):
            raise ValueError('Start at frame zero and increase within the clip')
        if result:
            prev = result[-1]
            gap = n-len(result)+1
            for j in range(1,gap):
                result.append(validate([a+(b-a)*j/gap for a,b in zip(prev,q)]))
        result.append(q)
    return result+[result[-1]]*(count-len(result))
