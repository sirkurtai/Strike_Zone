# Konuma bağlı parmak modeli (iOS ölçümlerine göre): başparmak ekranın kenarlarında dikleşir, temas alanı küçülür.
# Genişlik = 2 x yarıçap; iPhone basamakları ~48.6 / 72.8 / 97.1
W=737
def radius(x,hard):
    f=x/W
    edge = f<0.2 or f>0.78          # en sol ve sağ kenar: parmak ucu
    base = 24.3 if edge else 36.4   # normal basış yarıçapı (genişlik 48.6 / 72.8)
    return base+(12.15 if hard else 0)  # sert basış bir basamak üst (72.8 / 97.1)
