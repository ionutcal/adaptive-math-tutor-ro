import random
import datetime

def format_semn(n):
    """Functie de ajutor pentru a formata corect + si - in ecuatii"""
    if n == 0: 
        return ""
    return f"+ {n}" if n > 0 else f"- {abs(n)}"

def genereaza_problema_math(tip_exercitiu, nivel):
    ecuatie_latex = ""
    
    nume = random.choice(["Ana", "Alex", "Mihai", "Elena", "Andrei", "Maria", "Vlad", "Ioana"])
    nume2 = random.choice(["Bogdan", "Cristi", "Diana", "Sara", "Matei", "Teo"])
    
    # Sistem corect gramatical pentru obiecte (Singular, Plural, Articol)
    lista_obiecte = [
        {"sg": "caiet", "pl": "caiete", "art": "Un"},
        {"sg": "pix", "pl": "pixuri", "art": "Un"},
        {"sg": "carte", "pl": "cărți", "art": "O"},
        {"sg": "creion", "pl": "creioane", "art": "Un"},
        {"sg": "minge", "pl": "mingi", "art": "O"},
        {"sg": "jucărie", "pl": "jucării", "art": "O"}
    ]
    obiect_ales = random.choice(lista_obiecte)
    obj_sg = obiect_ales["sg"]
    obj_pl = obiect_ales["pl"]
    art = obiect_ales["art"]

    

    # =========================================================================
    # 1. ARITMETICA SI CLASELE PRIMARE (1-4)
    # =========================================================================
    if tip_exercitiu == 'adunare_scadere':
        if nivel == 1: 
            a = random.randint(11, 99)
            b = random.randint(11, 99)
            while a == b: 
                b = random.randint(11, 99)
            ecuatie_latex = f"\\text{{Calculează: }} {a} + {b} = ?" if random.choice([True, False]) else f"\\text{{Calculează: }} {a+b} - {a} = ?"
        elif nivel == 2: 
            a, b, c = random.randint(100, 500), random.randint(50, 200), random.randint(20, 100)
            ecuatie_latex = f"\\text{{Calculează: }} {a} - {b} + {c}"
        else: 
            x = random.randint(150, 500)
            a = random.randint(100, 300)
            ecuatie_latex = f"\\text{{Află termenul necunoscut: }} x + {a} = {x+a}" if random.choice([True, False]) else f"\\text{{Află termenul necunoscut: }} x - {a} = {x-a}"

    elif tip_exercitiu == 'inmultire_impartire':
        if nivel == 1: 
            a = random.randint(3, 10)
            b = random.randint(3, 10)
            while a == b: 
                b = random.randint(3, 10)
            ecuatie_latex = f"\\text{{Calculează: }} {a} \\times {b}" if random.choice([True, False]) else f"\\text{{Calculează: }} {a*b} : {a}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Calculează: }} {random.randint(12, 45)} \\times {random.randint(4, 9)}"
        else: 
            impartitor = random.randint(5, 12)
            cat = random.randint(10, 25)
            rest = random.randint(1, impartitor - 1)
            deimpartit = impartitor * cat + rest
            ecuatie_latex = f"\\text{{Află restul împărțirii numărului }} {deimpartit} \\text{{ la }} {impartitor}."

    elif tip_exercitiu == 'ordinea_op':
        if nivel == 1: 
            a, b, c = random.randint(5, 20), random.randint(2, 9), random.randint(2, 9)
            ecuatie_latex = f"\\text{{Calculează: }} {a} + {b} \\times {c}"
        elif nivel == 2: 
            a, b, c, d = random.randint(10, 40), random.randint(2, 10), random.randint(2, 5), random.randint(5, 20)
            ecuatie_latex = f"\\text{{Calculează: }} ({a} - {b}) \\times {c} + {d}"
        else: 
            c = random.randint(2, 5)
            rez_paranteza = random.randint(2, 10) * c
            a = random.randint(30, 80)
            b = a - rez_paranteza
            ecuatie_latex = f"\\text{{Calculează: }} [{a} - ({b - random.randint(1,5)} + {random.randint(1,5)})] : {c}"

    elif tip_exercitiu == 'unitati_masura':
        template = random.choice([1, 2, 3])
        if nivel == 1:
            if template == 1: 
                ecuatie_latex = f"\\text{{Transformă }} {random.randint(2, 25)} \\text{{ kilometri (km) în metri (m).}}"
            elif template == 2: 
                ecuatie_latex = f"\\text{{Transformă }} {random.randint(2, 15)} \\text{{ kilograme (kg) în grame (g).}}"
            else: 
                ecuatie_latex = f"\\text{{Transformă }} {random.randint(2, 5) * 60} \\text{{ minute în ore.}}"
        elif nivel == 2:
            m = random.randint(2, 8)
            cm = random.randint(20, 90)
            ecuatie_latex = f"\\text{{Calculează: }} {m} \\text{{ m }} + {cm} \\text{{ cm (rezultatul în centimetri).}}"
        else:
            ecuatie_latex = f"\\text{{Transformă }} {random.randint(2, 15)} \\text{{ metri pătrați (m}}^2) \\text{{ în centimetri pătrați (cm}}^2)."

    elif tip_exercitiu == 'probleme_text':
        template = random.choice([1, 2, 3, 4])
        
        if nivel == 1:
            if template == 1: 
                a, b = random.randint(10, 50), random.randint(2, 15)
                ecuatie_latex = f"\\text{{Suma a două numere este {a+b}, iar diferența lor este {a-b}.}} \\\\[5px] \\text{{Află numerele.}}"
            elif template == 2: 
                a = random.randint(10, 50)
                ecuatie_latex = f"\\text{{{nume} are {a*3} lei. Cumpără o carte de {a} lei.}} \\\\[5px] \\text{{Câți lei îi rămân?}}"
            elif template == 3: 
                a, b = random.randint(10, 50), random.randint(2, 15)
                ecuatie_latex = f"\\text{{{art.capitalize()} {obj_sg} costă {b} lei. Cât costă {a} {obj_pl}?}}"
            else: 
                cant1 = random.randint(2, 5)
                cant2 = random.randint(6, 10)
                pret_unitar = random.randint(3, 8)
                ecuatie_latex = f"\\text{{Dacă {cant1} caiete costă {cant1 * pret_unitar} lei,}} \\\\[5px] \\text{{cât costă {cant2} caiete?}}"
                
        elif nivel == 2:
            if template == 1: 
                pret_p = random.randint(2, 5)
                pret_c = random.randint(4, 10)
                while pret_p == pret_c: 
                    pret_c = random.randint(4, 10)
                ecuatie_latex = f"\\text{{3 pixuri și 2 {obj_pl} costă {3*pret_p + 2*pret_c} lei.}} \\\\[5px] \\text{{1 pix și 2 {obj_pl} costă {1*pret_p + 2*pret_c} lei.}} \\\\[5px] \\text{{Cât costă un pix?}}"
            elif template == 2: 
                ecuatie_latex = f"\\text{{Vârsta lui {nume} este de 3 ori mai mare decât a lui {nume2}.}} \\\\[5px] \\text{{Împreună au {4 * random.randint(5, 12)} ani.}} \\\\[5px] \\text{{Câți ani are {nume2}?}}"
            elif template == 3: 
                ecuatie_latex = f"\\text{{Un tren parcurge {random.randint(10, 30) * 10} km în {random.randint(2, 5)} ore.}} \\\\[5px] \\text{{Ce viteză medie are?}}"
            else: 
                iepuri = random.randint(2, 8)
                gaini = random.randint(5, 15)
                ecuatie_latex = f"\\text{{Într-o curte sunt găini și iepuri.}}\\\\[5px] \\text{{În total sunt {iepuri+gaini} capete și {iepuri*4 + gaini*2} de picioare.}} \\\\[5px] \\text{{Câți iepuri sunt?}}"
                
        else: # NIVEL 3
            if template == 1:
                # Probleme cu debit / muncă împreună
                perechi = [(6, 3, 2), (12, 4, 3), (10, 15, 6), (20, 5, 4), (30, 15, 10)]
                t1, t2, _ = random.choice(perechi)
                ecuatie_latex = f"\\text{{Un muncitor termină o lucrare în {t1} ore, iar altul în {t2} ore.}}\\\\[5px] \\text{{În câte ore o termină dacă muncesc împreună?}}"
            elif template == 2:
                # Probleme complexe cu vârste
                F = random.randint(6, 14)
                x = random.randint(3, 10) 
                T = 2 * F + x 
                ecuatie_latex = f"\\text{{Un tată are {T} de ani, iar fiul său are {F} ani.}}\\\\[5px] \\text{{Peste câți ani vârsta tatălui va fi dublul vârstei fiului?}}"
            elif template == 3:
                # Probleme de întâlnire (Viteză x Timp = Distanță)
                viteza1 = random.choice([60, 70, 80])
                viteza2 = random.choice([40, 50, 60])
                timp = random.randint(2, 5)
                distanta = (viteza1 + viteza2) * timp
                ecuatie_latex = f"\\text{{Două mașini pornesc una spre alta de la {distanta} km distanță.}}\\\\[5px] \\text{{Prima are {viteza1} km/h, a doua {viteza2} km/h.}}\\\\[5px] \\text{{După câte ore se întâlnesc?}}"
            else:
                # Numere consecutive
                x = random.randint(10, 30)
                suma = x + (x + 1) + (x + 2)
                ecuatie_latex = f"\\text{{Suma a 3 numere consecutive este {suma}.}}\\\\[5px] \\text{{Care este cel mai mic număr dintre ele?}}"

    # =========================================================================
    # 2. FRACTII SI ZECIMALE (CLASELE 5-6)
    # =========================================================================
    elif tip_exercitiu == 'fractii_ordinare':
        if nivel == 1:
            n = random.randint(3, 11)
            numarator1 = random.randint(1, n-1)
            numarator2 = random.randint(1, n-1)
            while numarator1 == numarator2: 
                numarator2 = random.randint(1, n-1)
            ecuatie_latex = f"\\text{{Calculează: }} \\frac{{{numarator1}}}{{{n}}} + \\frac{{{numarator2}}}{{{n}}}"
        elif nivel == 2: 
            num1 = random.randint(2, 5)
            num2 = random.randint(3, 7)
            while num1 == num2: 
                num2 = random.randint(3, 7)
            ecuatie_latex = f"\\text{{Aduceți la același numitor și calculați: }} \\frac{{1}}{{{num1}}} + \\frac{{1}}{{{num2}}}"
        else: 
            ecuatie_latex = f"\\text{{Calculează: }} \\left( \\frac{{1}}{{2}} + \\frac{{1}}{{4}} \\right) : \\frac{{{random.randint(2,5)}}}{{{random.choice([4, 8, 12])}}}"

    elif tip_exercitiu == 'fractii_zecimale':
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Calculează: }} {random.randint(1, 15)}.{random.randint(1, 9)} + {random.randint(1, 10)}.{random.randint(1, 9)}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Calculează: }} {random.randint(10, 50)}.{random.choice([25, 50, 75])} - {random.randint(1, 9)}.{random.choice([10, 20, 80])}"
        else: 
            ecuatie_latex = f"\\text{{Calculează: }} {random.randint(2, 9)}.{random.choice([2, 4, 5, 8])} \\times {random.choice([10, 100, 1000])}"

    elif tip_exercitiu == 'procente_proportii':
        proc = random.choice([10, 20, 25, 50, 75])
        baza = random.randint(5, 50) * 10
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Cât reprezintă {proc}\\% din }} {baza}?"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Află numărul }} x \\text{{, știind că {proc}\\% din el este }} {int((proc/100)*baza)}."
        else: 
            ecuatie_latex = f"\\text{{Un obiect costă {baza} lei. Prețul se mărește cu {proc}\\%. Care este noul preț?}}"

    # =========================================================================
    # 3. ALGEBRA (CLASELE 6-8)
    # =========================================================================
    elif tip_exercitiu == 'intregi':
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Calculează: }} -{random.randint(5, 25)} + {random.randint(10, 40)}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Calculează: }} -{random.randint(3, 9)} \\times (-{random.randint(3, 9)}) - {random.randint(10, 50)}"
        else: 
            ecuatie_latex = f"\\text{{Calculează: }} (-{random.randint(2,4)})^{random.randint(2,3)} - (-{random.randint(1,3)})^{random.randint(2,4)}"

    elif tip_exercitiu == 'puteri':
        b = random.randint(2, 7)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Calculează: }} {b}^{random.randint(2,3)} + {random.randint(5,15)}^0"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Scrieți sub forma unei singure puteri: }} {b}^{random.randint(4,7)} \\times {b}^{random.randint(2,5)} : {b}^{random.randint(3,6)}"
        else: 
            ecuatie_latex = f"\\text{{Calculează: }} ({b}^{random.randint(2,4)})^{random.randint(2,3)} : {b}^{random.randint(3,5)}"
            
    elif tip_exercitiu == 'divizibilitate':
        n1 = random.randint(2, 8) * random.choice([2, 3, 5])
        n2 = random.randint(2, 8) * random.choice([2, 3, 5])
        while n1 == n2: 
            n2 = random.randint(2, 8) * random.choice([2, 3, 5])
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Care este cel mai mare divizor comun (CMMDC) pentru }} {n1} \\text{{ și }} {n2}?"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Care este cel mai mic multiplu comun (CMMMC) pentru }} {random.randint(4,12)} \\text{{ și }} {random.randint(6, 15)}?"
        else: 
            ecuatie_latex = f"\\text{{Descompune în factori primi numărul {random.randint(5, 20) * 10}.}}"
        
    elif tip_exercitiu == 'medii':
        if nivel == 1: 
            a = random.randint(5, 25)
            b = random.randint(15, 35)
            # Ne asigurăm că a != b și că suma lor este pară (pentru o medie exactă)
            while b == a or (a + b) % 2 != 0: 
                b = random.randint(15, 35)
            ecuatie_latex = f"\\text{{Care este media aritmetică a numerelor }} {a} \\text{{ și }} {b}?"
        elif nivel == 2: 
            a = random.randint(5, 15)
            b = random.randint(10, 25)
            while b == a: 
                b = random.randint(10, 25)
            c = random.randint(15, 35)
            # Ne asigurăm că c diferit de a și b, și că suma (a+b+c) se împarte la 3 perfect
            while c == a or c == b or (a + b + c) % 3 != 0: 
                c = random.randint(15, 40)
            ecuatie_latex = f"\\text{{Calculează media aritmetică a numerelor }} {a}, {b} \\text{{ și }} {c}."
        else: 
            perechi = [(2,8), (4,9), (3,12), (2,18), (5,20), (4,16), (9,16)]
            a, b = random.choice(perechi)
            ecuatie_latex = f"\\text{{Care este media geometrică a numerelor }} {a} \\text{{ și }} {b}?"

    elif tip_exercitiu == 'radicale':
        patrate = [4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144]
        if nivel == 1: 
            p1 = random.choice(patrate)
            p2 = random.choice(patrate[:6])
            while p1 == p2: 
                p2 = random.choice(patrate[:6])
            ecuatie_latex = f"\\text{{Calculează: }} \\sqrt{{{p1}}} + \\sqrt{{{p2}}}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Scoateți factorii de sub radical: }} \\sqrt{{{random.choice([8, 12, 18, 20, 24, 27, 32, 45, 50, 75])}}}"
        else: 
            ecuatie_latex = f"\\text{{Raționalizați numitorul: }} \\frac{{{random.randint(2, 10)}}}{{\\sqrt{{{random.choice([2, 3, 5, 7])}}}}}"

    elif tip_exercitiu == 'modul':
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Află valoarea absolută: }} |- {random.randint(10, 99)}|"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Rezolvă ecuația: }} |x {format_semn(random.randint(-10, 10))}| = {random.randint(2, 15)}"
        else: 
            r1, r2 = random.randint(1, 4), random.randint(5, 8)
            rad = random.randint(10, 20)
            ecuatie_latex = f"\\text{{Calculează: }} |{r1} - \\sqrt{{{rad}}}| + |{r2} - \\sqrt{{{rad}}}|"

    elif tip_exercitiu == 'calcul_algebric':
        a = random.randint(2, 7)
        b = random.randint(2, 7)
        while a == b: 
            b = random.randint(2, 7)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Desfaceți parantezele: }} {a}({b}x {format_semn(random.randint(-10, 10))})"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Aplicați formula: }} ({a}x {format_semn(random.randint(-5, 5))})^2"
        else: 
            ecuatie_latex = f"\\text{{Calculează: }} (x - {a})(x + {a}) + (x {format_semn(b)})^2"

    elif tip_exercitiu == 'grad1':
        x = random.randint(-10, 15)
        a = random.randint(2, 9)
        b = random.randint(-20, 20)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Rezolvă: }} x {format_semn(b)} = {x+b}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Rezolvă: }} {a}x {format_semn(b)} = {a*x + b}"
        else: 
            c = random.randint(1, 5)
            ecuatie_latex = f"\\text{{Rezolvă: }} {a+c}x {format_semn(b)} = {c}x {format_semn(a*x + b - c*x)}"

    elif tip_exercitiu == 'inecuatii':
        semn = random.choice(['<', '>', '\\le', '\\ge'])
        a, b, c = random.randint(2, 7), random.randint(-10, 10), random.randint(5, 30)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Află }} x \\in \\mathbb{{N}} \\text{{ pentru care: }} x {format_semn(b)} {semn} {c}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Rezolvă inecuația: }} {a}x {format_semn(b)} {semn} {c}"
        else: 
            ecuatie_latex = f"\\text{{Rezolvă în }} \\mathbb{{R}}: {a}x {format_semn(b)} {semn} {random.randint(1,3)}x {format_semn(c)}"

    elif tip_exercitiu == 'sisteme':
        x, y = random.randint(-5, 5), random.randint(-5, 5)
        a, b = random.randint(1, 4), random.randint(1, 4)
        c, d = random.randint(1, 4), random.randint(1, 4)
        # Asigurare ca determinantul nu este 0 (sa nu fie sisteme imposibile)
        while a*(-d) - c*b == 0: 
            c, d = random.randint(1, 4), random.randint(1, 4)
            
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Rezolvă sistemul: }} \\begin{{cases}} x + y = {x+y} \\\\ x - y = {x-y} \\end{{cases}}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Rezolvă sistemul: }} \\begin{{cases}} {a}x + y = {a*x+y} \\\\ x - y = {x-y} \\end{{cases}}"
        else: 
            ecuatie_latex = f"\\text{{Rezolvă sistemul: }} \\begin{{cases}} {a}x {format_semn(b)}y = {a*x+b*y} \\\\ {c}x {format_semn(-d)}y = {c*x-d*y} \\end{{cases}}"

    elif tip_exercitiu == 'grad2':
        x1, x2 = random.randint(-6, 6), random.randint(-6, 6)
        while x1 == x2: 
            x2 = random.randint(-6, 6)
        b, c = -(x1 + x2), x1 * x2
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Rezolvă ecuația: }} x^2 - {random.choice([4, 9, 16, 25, 36, 49, 64, 81])} = 0"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Află rădăcinile ecuației: }} x^2 {format_semn(b)}x {format_semn(c)} = 0"
        else: 
            a = random.choice([2, 3])
            ecuatie_latex = f"\\text{{Rezolvă: }} {a}x^2 {format_semn(a*b)}x {format_semn(a*c)} = 0"

    elif tip_exercitiu == 'functii':
        a, b = random.randint(2, 6), random.randint(-10, 10)
        x_val = random.randint(-5, 5)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Fie funcția }} f(x) = {a}x {format_semn(b)}. \\text{{ Calculează }} f({x_val})."
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Fie funcția }} f(x) = {a}x {format_semn(b)}. \\text{{ Află intersecția cu axa Oy.}}"
        else: 
            ecuatie_latex = f"\\text{{Află }} m \\text{{ dacă punctul }} A(1, {a + b}) \\text{{ aparține graficului }} f(x) = mx {format_semn(b)}."

    elif tip_exercitiu == 'probabilitati':
        if nivel == 1: 
            a, b = random.randint(3, 10), random.randint(3, 10)
            ecuatie_latex = f"\\text{{Într-o urnă sunt {a} bile albe și {b} negre.}}\\\\[5px] \\text{{Care este probabilitatea extragerii unei bile albe?}}"
        elif nivel == 2: 
            bilete = random.randint(20, 100)
            castigatoare = random.randint(2, 10)
            ecuatie_latex = f"\\text{{La o tombolă sunt {bilete} bilete, din care {castigatoare} sunt câștigătoare.}}\\\\[5px] \\text{{Care este probabilitatea de a extrage un bilet necâștigător?}}"
        else:
            div = random.choice([5, 10, 9])
            ecuatie_latex = f"\\text{{Află probabilitatea ca, alegând un număr de două cifre (10-99),}} \\\\[5px] \\text{{acesta să fie divizibil cu {div}.}}"

    # =========================================================================
    # 4. GEOMETRIE
    # =========================================================================
    elif tip_exercitiu == 'geometrie_plana':
        L = random.randint(10, 40)
        l = random.randint(3, L-2)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Perimetrul unui triunghi echilateral este {L*3} cm.}} \\\\[5px] \\text{{Cât este latura sa?}}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Un dreptunghi are lungimea {L} cm și lățimea {l} cm. Află aria.}}"
        else: 
            ecuatie_latex = f"\\text{{Într-un trapez dreptunghic, bazele au {L} cm și {l} cm,}} \\\\[5px] \\text{{ iar înălțimea este {random.randint(3,10)} cm. Află aria.}}"

    elif tip_exercitiu == 'triunghi_patrulater':
        if nivel == 1:
            u1 = random.randint(30, 80)
            u2 = random.randint(30, 80)
            ecuatie_latex = f"\\text{{Într-un }}\\Delta ABC\\text{{, }} \\angle A = {u1}^\\circ \\text{{ și }} \\angle B = {u2}^\\circ. \\\\[5px] \\text{{ Care este măsura unghiului }} C?"
        elif nivel == 2:
            d1, d2 = random.randint(4, 20), random.randint(4, 20)
            while d1 == d2: 
                d2 = random.randint(4, 20)
            ecuatie_latex = f"\\text{{Care este aria unui romb cu diagonalele de }} {d1} \\text{{ cm și }} {d2} \\text{{ cm?}}"
        else:
            ecuatie_latex = f"\\text{{Un paralelogram are o latură de {random.randint(5, 15)} cm și înălțimea}} \\\\[5px] \\text{{ corespunzătoare de {random.randint(3, 10)} cm. Află aria.}}"

    elif tip_exercitiu == 'cercuri':
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Diametrul unui cerc este de }} {random.randint(5, 30) * 2} \\text{{ cm.}} \\\\[5px] \\text{{ Care este lungimea razei sale?}}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Care este lungimea (perimetrul) unui cerc cu raza de }} {random.randint(3, 15)} \\text{{ cm?}}"
        else: 
            R = random.randint(4, 15)
            ecuatie_latex = f"\\text{{Aria unui disc este }} {R*R}\\pi \\text{{ cm}}^2. \\\\[5px] \\text{{ Care este lungimea razei?}}"

    elif tip_exercitiu == 'pitagora_trigo':
        # Extindem lista de triplete pitagoreice (inclusiv multipli comuni)
        triplete = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17), (12, 16, 20)]
        c1, c2, ip = random.choice(triplete)
        
        if nivel == 1: 
            # Alegem aleatoriu dacă cere ipotenuza sau cateta
            if random.choice([True, False]):
                ecuatie_latex = f"\\text{{Într-un }}\\Delta ABC\\text{{ dreptunghic, catetele au {c1} cm și {c2} cm.}}\\\\[5px] \\text{{Află ipotenuza.}}"
            else:
                ecuatie_latex = f"\\text{{Într-un }}\\Delta ABC\\text{{ dreptunghic, o catetă este {c1} cm,}}\\\\[5px] \\text{{ iar ipotenuza {ip} cm. Află cealaltă catetă.}}"
        
        elif nivel == 2: 
            # Alegem aleatoriu figura geometrică (dreptunghi sau romb)
            figura = random.choice(['dreptunghi', 'romb'])
            if figura == 'dreptunghi':
                ecuatie_latex = f"\\text{{Un dreptunghi are laturile de {c1} cm și {c2} cm.}}\\\\[5px] \\text{{Află lungimea diagonalei.}}"
            else:
                # Folosim c1 și c2 ca jumătăți de diagonale pentru romb
                ecuatie_latex = f"\\text{{Diagonalele unui romb sunt {c1*2} cm și {c2*2} cm.}}\\\\[5px] \\text{{Află perimetrul rombului.}}"
                
        else: 
            # Nivelul 3: Calcul trigonometric dinamic cu unghiuri standard
            unghiuri = ["30^\\circ", "45^\\circ", "60^\\circ"]
            f1 = random.choice(["\\sin", "\\cos", "\\tan", "\\cot"])
            f2 = random.choice(["\\sin", "\\cos", "\\tan", "\\cot"])
            u1 = random.choice(unghiuri)
            u2 = random.choice(unghiuri)
            semn = random.choice(["+", "-", "\\cdot"])
            ecuatie_latex = f"\\text{{Calculează valoarea exactă: }}\\\\[5px] {f1}({u1}) {semn} {f2}({u2})"
            
    elif tip_exercitiu == 'trigonometrie':
        unghiuri = ["30^\\circ", "45^\\circ", "60^\\circ"]
        
        if nivel == 1: 
            # Cerem sin, cos, tan sau cot, randomizând și numerele
            triplete = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)]
            c1, c2, ip = random.choice(triplete)
            func = random.choice(['\\sin', '\\cos', '\\tan', '\\cot'])
            
            if func == '\\sin':
                desc = f"\\text{{ cateta opusă unghiului }} x \\text{{ este {c1},}}\\\\[5px] \\text{{ iar ipotenuza este {ip}}}"
            elif func == '\\cos':
                desc = f"\\text{{ cateta alăturată unghiului }} x \\text{{ este {c2},}}\\\\[5px] \\text{{ iar ipotenuza este {ip}}}"
            elif func == '\\tan':
                desc = f"\\text{{ cateta opusă lui }} x \\text{{ este {c1},}}\\\\[5px] \\text{{ iar cea alăturată este {c2}}}"
            else:
                desc = f"\\text{{ cateta alăturată lui }} x \\text{{ este {c2},}}\\\\[5px] \\text{{ iar cea opusă este {c1}}}"
                
            ecuatie_latex = f"\\text{{Într-un }}\\Delta\\text{{ dreptunghic,}} {desc}.\\\\[5px] \\text{{Care este valoarea pentru }} {func}(x)?"
            
        elif nivel == 2: 
            # Expresii trigonometrice dinamice cu coeficienți
            f1 = random.choice(["\\sin", "\\cos"])
            f2 = random.choice(["\\tan", "\\cot", "\\cos", "\\sin"])
            u1 = random.choice(unghiuri)
            u2 = random.choice(unghiuri)
            coef1 = random.choice(["2", "3", "4", ""])
            coef2 = random.choice(["2", "3", ""])
            ecuatie_latex = f"\\text{{Calculează valoarea exactă pentru: }}\\\\[5px] {coef1}{f1}({u1}) + {coef2}{f2}({u2})"
            
        else: 
            # Nivel 3: Identități trigonometrice fundamentale amestecate
            template = random.choice([1, 2, 3])
            u1 = random.choice(unghiuri)
            u2 = random.choice(unghiuri)
            
            if template == 1:
                # Verifică dacă știe că sin^2 + cos^2 = 1, indiferent de unghiul u1
                ecuatie_latex = f"\\text{{Calculează: }}\\\\[5px] \\sin^2({u1}) + \\cos^2({u1}) + \\tan({u2})"
            elif template == 2:
                # Verifică dacă știe că sin/cos = tan, rezultatul fiind mereu 0
                ecuatie_latex = f"\\text{{Calculează: }}\\\\[5px] \\frac{{\\sin({u1})}}{{\\cos({u1})}} - \\tan({u1})"
            else:
                # Exercițiu clasic de calcul
                ecuatie_latex = "\\text{Calculează: }\\\\[5px] \\sin(30^\\circ) \\cdot \\cos(60^\\circ) + \\cos(30^\\circ) \\cdot \\sin(60^\\circ)"

    elif tip_exercitiu == 'geometrie_spatiu':
        L = random.randint(3, 10)
        if nivel == 1: 
            ecuatie_latex = f"\\text{{Care este volumul unui cub cu muchia de }} {L} \\text{{ cm?}}"
        elif nivel == 2: 
            ecuatie_latex = f"\\text{{Un paralelipiped are }} L={L+2}, l={L}, h={L*2}.\\text{{ Află volumul său.}}"
        else: 
            ecuatie_latex = f"\\text{{Suma tuturor muchiilor unui cub este {L * 12} cm.}}\\\\[5px] \\text{{ Află volumul cubului.}}"



    if not ecuatie_latex:
        ecuatie_latex = "\\text{Eroare: Exercițiu nedefinit.}"
        
    return ecuatie_latex

def genereaza_problema_saptamanii(clasa):
    an, saptamana, _ = datetime.date.today().isocalendar()
    
    # Înghețăm Random-ul ca toți copiii din aceeași clasă să aibă ACCEAȘI problemă
    random.seed(f"saptamana-{an}-{saptamana}-clasa-{clasa}")
    
    n1 = random.randint(10, 50)
    n2 = random.randint(2, 9)
    if clasa <= 4:
        ecuatie = f"({n1} \\times {n2}) - {random.randint(5, 20)} = ?"
    elif clasa <= 6:
        ecuatie = f"\\text{{Calculează }} \\frac{{1}}{{{n2}}} \\text{{ din }} {n1 * n2} \\text{{ adunat cu }} {n2}^2."
    else:
        ecuatie = f"\\text{{Rezolvă în }} \\mathbb{{R}}: {n2}x {format_semn(random.randint(-10, 10))} = {n1}"
        
    # Resetăm Random-ul ca să nu stricăm restul aplicației
    random.seed() 
    return ecuatie