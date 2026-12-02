def num(s):
    s = s.replace("**", "").replace(",", "").replace("%", "").strip()
    return float(s)
print(num("**0.960**"))
