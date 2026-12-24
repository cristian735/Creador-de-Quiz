"""Retos reproducibles con una solución distinta por fila en ambos sentidos."""


def retos():
    def banco(title, direct, inverse, rows, ref="ency"):
        return ("Lógica y cálculo", title, direct, inverse, ref,
                [(str(a), str(b)) for a, b in rows])

    def series(n):
        step = 1 + n % (4 + n // 15)
        return ", ".join(str(n - step*i) for i in range(4, 0, -1))

    def hora(minutes):
        return f"{minutes//60:02d}:{minutes%60:02d}"

    def tiempo(minutes):
        return f"{minutes//60} h {minutes%60} min"

    def equation(n):
        a, b = 2+n%9, 1+n%17
        return f"{a}x + {b} = {a*n+b}"

    def percentage(n):
        p = (50, 25, 20, 10, 5, 4, 2, 1)[n*8//240]
        return f"{p} % de {100*n//p}"

    def sequence(n):
        return ", ".join(str(n*i) for i in (1, 2, 4, 8))

    numbers = range(1, 241)
    yield banco("Series numéricas", "¿Qué número sigue con el mismo salto? {}, …",
                "¿Qué serie continúa con {} si mantienes el salto?",
                ((series(n), n) for n in range(20, 260)))
    yield banco("Dobles y patrones", "Si cada término se duplica, ¿qué sigue? {}, …",
                "¿Qué serie de dobles continúa con {}?",
                ((sequence(n), 16*n) for n in range(1, 101)))
    yield banco("Encuentra la incógnita", "¿Cuánto vale x en {}?",
                "¿Qué igualdad se cumple si x vale {}?",
                ((equation(n), n) for n in range(1, 151)))
    yield banco("Porcentajes", "¿Cuánto es el {}?", "¿Qué cálculo da {}?",
                ((percentage(n), n) for n in range(1, 240)))
    yield banco("Cuadrados y raíces", "¿Cuánto es {} al cuadrado?",
                "¿Cuál es la raíz cuadrada positiva de {}?",
                ((n, n*n) for n in range(1, 101)))
    yield banco("Cubos perfectos", "¿Cuánto es {} al cubo?",
                "¿Cuál es la raíz cúbica de {}?",
                ((n, n**3) for n in range(1, 61)))
    yield banco("Reloj y duración", "¿Cuánto tiempo pasa de {} el mismo día?",
                "¿Qué intervalo del mismo día dura {}?",
                ((f"{hora(n*3)} a {hora(n*4)}", tiempo(n)) for n in numbers))
    yield banco("Horas y minutos", "¿Cuántos minutos son {}?",
                "¿A qué duración equivalen {} minutos?",
                ((tiempo(n), n) for n in range(61, 781, 3)), "si")
    yield banco("Código binario", "¿Qué valor decimal tiene el binario {}?",
                "¿Cómo se escribe {} en binario?",
                ((format(n, "b"), n) for n in range(2, 256)))
    yield banco("Hexadecimal", "¿Qué valor decimal tiene el hexadecimal {}?",
                "¿Cómo se escribe {} en hexadecimal?",
                ((format(n, "X"), n) for n in range(10, 256)))
    yield banco("Perímetros", "Un rectángulo mide {}. ¿Cuánto suma su contorno?",
                "¿Qué rectángulo tiene un perímetro de {}?",
                ((f"{n-n//3} cm por {n//3} cm", f"{2*n} cm") for n in range(4, 154)))
    yield banco("Ángulos", "¿Qué ángulo suma 180° con {}?",
                "¿Cuál es el suplementario de {}?",
                ((f"{n}°", f"{180-n}°") for n in range(1, 90)))
    yield banco("Fracciones equivalentes", "Simplifica la fracción {}.",
                "¿Qué fracción equivale a {}?",
                ((f"{n*(2+n%8)}/{(n+1)*(2+n%8)}", f"{n}/{n+1}") for n in range(1, 101)))
    yield banco("Distancias", "¿Cuántos metros hay en {}?",
                "¿Qué distancia equivale a {} metros?",
                ((f"{n//10},{n%10} km", n*100) for n in numbers), "si")
    yield banco("Días y semanas", "¿Cuántos días suman {}?",
                "¿Qué periodo equivale a {} días?",
                ((f"{n//7} semanas y {n%7} " + ("día" if n%7==1 else "días"), n)
                 for n in range(14, 254)))
