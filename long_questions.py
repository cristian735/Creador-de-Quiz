"""Preguntas de vídeo largo agrupadas por tipo de respuesta y dificultad creciente."""

import random

from long_geography import LONG_QUESTION_COUNT, LONG_TOPIC, geography_questions

# Cada bloque contiene 15 pares pista=respuesta, de menor a mayor dificultad.
BANKS = {
    "Historia": [
        ("¿En qué año ocurrió {}?", """
la llegada de Colón a América=1492
el inicio de la Primera Guerra Mundial=1914
el fin de la Segunda Guerra Mundial=1945
la caída del muro de Berlín=1989
la llegada del primer ser humano a la Luna=1969
el inicio de la Revolución francesa=1789
el comienzo de la Guerra Civil española=1936
la aprobación de la Constitución de Cádiz=1812
la caída de Constantinopla en manos otomanas=1453
la declaración de independencia de Estados Unidos=1776
la batalla de Waterloo=1815
la firma del Tratado de Versalles tras la Gran Guerra=1919
la batalla de Lepanto=1571
la Paz de Westfalia=1648
la batalla de las Navas de Tolosa=1212
"""),
        ("¿Quién {}?", """
fue el primer emperador romano=Augusto
fue derrotado en Waterloo=Napoleón Bonaparte
lideró la independencia india mediante la no violencia=Mahatma Gandhi
fue el primer presidente de Estados Unidos=George Washington
pintó la Mona Lisa=Leonardo da Vinci
culminó la primera vuelta al mundo por mar=Juan Sebastián Elcano
inició la Reforma con sus 95 tesis=Martín Lutero
fundó el Imperio mongol=Gengis Kan
fue coronado emperador en Roma en el año 800=Carlomagno
lideró a los bolcheviques en octubre de 1917=Lenin
promovió la perestroika=Mijaíl Gorbachov
dirigió la unificación alemana como canciller prusiano=Otto von Bismarck
fue el último zar de Rusia=Nicolás II
fundó el emirato independiente de Córdoba=Abderramán I
fue el primer emperador de la China unificada=Qin Shi Huang
"""),
        ("¿Qué civilización {}?", """
construyó las pirámides de Guiza=Egipcia
construyó el Coliseo de Roma=Romana
creó los juegos olímpicos de la Antigüedad=Griega
levantó Machu Picchu=Inca
fundó Tenochtitlan=Mexica
construyó la ciudad de Chichén Itzá=Maya
desarrolló la escritura cuneiforme en Uruk=Sumeria
fundó la colonia de Gadir=Fenicia
construyó el palacio de Cnosos=Minoica
tuvo como rey a Hammurabi=Babilónica
levantó Persépolis=Persa
tuvo su capital en Hattusa=Hitita
levantó los palacios reales de Nínive durante el reinado de Senaquerib=Asiria
construyó Angkor Wat=Jemer
talló las cabezas colosales de La Venta=Olmeca
"""),
        ("¿En qué ciudad {}?", """
se levantó la torre Eiffel para la exposición de 1889=París
se construyó el Muro que cayó en 1989=Berlín
nació la democracia de Pericles=Atenas
se alzó el Circo Máximo=Roma
se celebraron los Juegos Olímpicos de 1992=Barcelona
se firmó la Constitución española de 1812=Cádiz
estalló el motín del té de 1773=Boston
fue asesinado el archiduque Francisco Fernando=Sarajevo
se celebraron los juicios contra los principales dirigentes nazis=Núremberg
se reunió el congreso europeo de 1814 y 1815=Viena
gobernaron los Médici durante el Renacimiento=Florencia
se firmó el tratado que creó la Unión Europea=Maastricht
terminaba el primer ferrocarril peninsular español que salía de Barcelona=Mataró
se celebró el concilio católico iniciado en 1545=Trento
se firmó el tratado hispanoportugués de 1494=Tordesillas
"""),
        ("¿Qué término histórico describe {}?", """
la vida sin residencia fija=Nomadismo
el intercambio directo de bienes sin dinero=Trueque
la escritura sobre piedra mediante figuras en el antiguo Egipto=Escritura jeroglífica
el gobierno encabezado por un rey=Monarquía
la creencia en varios dioses=Politeísmo
el sistema medieval de feudos y vasallaje=Feudalismo
la concentración del poder en un monarca sin límites legales efectivos=Absolutismo
la recuperación de modelos clásicos en el arte europeo del siglo XV=Renacimiento
el movimiento del siglo XVIII que defendió la razón y el progreso=Ilustración
la venta estatal de bienes expropiados a la Iglesia en España=Desamortización
el control electoral local por personas influyentes en la Restauración=Caciquismo
la alternancia pactada entre conservadores y liberales en la Restauración=Turnismo
la búsqueda de autosuficiencia económica=Autarquía
la política de acumular metales preciosos mediante una balanza comercial favorable=Mercantilismo
la doctrina que considera la tierra la fuente principal de riqueza=Fisiocracia
"""),
    ],
    "Biología": [
        ("¿Qué órgano {}?", """
bombea la sangre=Corazón
almacena la orina=Vejiga
mezcla los alimentos con jugo gástrico=Estómago
produce la bilis=Hígado
filtra la sangre para formar orina=Riñón
produce insulina=Páncreas
almacena la bilis=Vesícula biliar
absorbe la mayoría de los nutrientes=Intestino delgado
conduce el alimento desde la faringe al estómago=Esófago
contiene los alvéolos respiratorios=Pulmón
produce tiroxina=Tiroides
filtra la sangre y elimina glóbulos rojos envejecidos=Bazo
permite la maduración de los linfocitos T=Timo
segrega la hormona del crecimiento=Hipófisis
produce cortisol en su corteza=Glándula suprarrenal
"""),
        ("¿Qué estructura celular {}?", """
contiene la mayor parte del ADN humano=Núcleo
regula el paso de sustancias entre la célula y su entorno=Membrana plasmática
da rigidez a las células vegetales gracias a la celulosa=Pared celular
realiza la fotosíntesis en plantas=Cloroplasto
almacena agua y mantiene la turgencia vegetal=Vacuola central
produce la mayor parte del ATP en la respiración aerobia humana=Mitocondria
traduce el ARN mensajero en proteínas=Ribosoma
modifica y empaqueta proteínas en cisternas apiladas=Aparato de Golgi
digiere residuos mediante enzimas ácidas en células animales=Lisosoma
forma una red de filamentos que sostiene la célula=Citoesqueleto
sintetiza lípidos y carece de ribosomas adheridos=Retículo endoplasmático liso
ensambla subunidades ribosómicas dentro del núcleo=Nucléolo
degrada peróxido de hidrógeno mediante catalasa=Peroxisoma
organiza los microtúbulos en células animales=Centrosoma
degrada proteínas marcadas con ubiquitina=Proteasoma
"""),
        ("¿Cómo se llama el proceso de {}?", """
fabricar materia orgánica usando luz, agua y dióxido de carbono=Fotosíntesis
transformar alimentos en moléculas absorbibles=Digestión
iniciar el desarrollo de una semilla en una plántula=Germinación
transportar polen desde la antera hasta el estigma=Polinización
unir dos gametos=Fecundación
transformar una oruga en mariposa=Metamorfosis
perder agua en forma de vapor por los estomas=Transpiración
dividir el núcleo conservando el número de cromosomas=Mitosis
reducir a la mitad la dotación cromosómica mediante dos divisiones=Meiosis
pasar agua por una membrana semipermeable por diferencias de concentración=Ósmosis
copiar el ADN antes de la división celular=Replicación
sintetizar ARN a partir de ADN=Transcripción
fabricar una proteína a partir de ARN mensajero=Traducción
englobar partículas sólidas grandes mediante la membrana celular=Fagocitosis
muerte celular programada con fragmentación en cuerpos celulares=Apoptosis
"""),
        ("¿A qué grupo pertenece {}?", """
el delfín=Mamíferos
el pingüino=Aves
la rana=Anfibios
la tortuga=Reptiles
la mariposa=Insectos
la araña=Arácnidos
el pulpo=Moluscos
el cangrejo=Crustáceos
la lombriz de tierra=Anélidos
la estrella de mar=Equinodermos
la medusa=Cnidarios
la esponja marina=Poríferos
la tenia=Platelmintos
el gusano intestinal Ascaris=Nematodos
el ciempiés=Miriápodos
"""),
        ("¿Qué término define {}?", """
el lugar donde vive una especie=Hábitat
el conjunto de seres vivos y su entorno físico=Ecosistema
la variedad de formas de vida=Biodiversidad
los individuos de una especie que viven en una zona=Población
un organismo que obtiene energía comiendo plantas=Herbívoro
el conjunto de poblaciones que conviven en un área=Comunidad
la función y los recursos de una especie en su ecosistema=Nicho ecológico
una relación entre especies que beneficia a ambas=Mutualismo
una relación donde uno se beneficia y perjudica al hospedador=Parasitismo
una relación donde uno se beneficia sin afectar al otro=Comensalismo
la disputa por recursos limitados=Competencia
la sustitución gradual de comunidades en un lugar=Sucesión ecológica
el enriquecimiento excesivo de nutrientes en un lago=Eutrofización
el aumento de concentración de tóxicos entre niveles tróficos=Biomagnificación
el máximo de individuos que un ambiente puede mantener=Capacidad de carga
"""),
    ],
    "Lengua": [
        ("¿Quién escribió «{}»?", """
Don Quijote de la Mancha=Miguel de Cervantes
Romeo y Julieta=William Shakespeare
El principito=Antoine de Saint-Exupéry
Platero y yo=Juan Ramón Jiménez
La casa de Bernarda Alba=Federico García Lorca
Rimas y leyendas=Gustavo Adolfo Bécquer
Campos de Castilla=Antonio Machado
Fuenteovejuna=Lope de Vega
La vida es sueño=Calderón de la Barca
Cien años de soledad=Gabriel García Márquez
La Regenta=Leopoldo Alas, Clarín
Fortunata y Jacinta=Benito Pérez Galdós
Luces de bohemia=Ramón del Valle-Inclán
Los pazos de Ulloa=Emilia Pardo Bazán
El árbol de la ciencia=Pío Baroja
"""),
        ("¿Qué palabra significa lo mismo que «{}»?", """
veloz=Rápido
contento=Alegre
enorme=Gigante
empezar=Comenzar
terminar=Finalizar
escaso=Exiguo
valiente=Intrépido
extraño=Insólito
duradero=Perdurable
sereno=Tranquilo
conciso=Breve
tenaz=Persistente
inocuo=Inofensivo
taciturno=Callado
fidedigno=Fiable
"""),
        ("¿Cuál es el antónimo de «{}»?", """
alto=Bajo
limpio=Sucio
oscuro=Claro
cerca=Lejos
lleno=Vacío
generoso=Avaro
abundante=Escaso
frágil=Resistente
flexible=Rígido
optimista=Pesimista
explícito=Implícito
provisional=Definitivo
verosímil=Inverosímil
lícito=Ilícito
prolijo en palabras=Conciso
"""),
        ("¿En qué tiempo verbal está «{}»?", """
yo canto=Presente de indicativo
ayer canté=Pretérito perfecto simple
mañana cantaré=Futuro simple
antes cantaba=Pretérito imperfecto de indicativo
hoy he cantado=Pretérito perfecto compuesto de indicativo
yo cantaría=Condicional simple
ya había cantado=Pluscuamperfecto de indicativo
para entonces habré cantado=Futuro compuesto
yo habría cantado=Condicional compuesto
ojalá cante=Presente de subjuntivo
si cantara=Imperfecto de subjuntivo
ojalá haya cantado=Perfecto compuesto de subjuntivo
si hubiera cantado=Pluscuamperfecto de subjuntivo
apenas hube cantado=Pretérito anterior
quien cantare=Futuro simple de subjuntivo
"""),
        ("¿Qué término designa {}?", """
una palabra que nombra seres u objetos=Sustantivo
una palabra que expresa una cualidad del sustantivo=Adjetivo
una palabra que se conjuga en persona y tiempo=Verbo
la sílaba que recibe el mayor acento de una palabra=Sílaba tónica
dos vocales en una misma sílaba=Diptongo
dos vocales contiguas en sílabas distintas=Hiato
tres vocales en una misma sílaba=Triptongo
un afijo que precede a la raíz=Prefijo
un afijo que sigue a la raíz=Sufijo
la atribución de rasgos humanos a objetos=Personificación
una exageración intencionada=Hipérbole
la repetición de sonidos semejantes en un verso=Aliteración
la repetición de palabras al comienzo de versos sucesivos=Anáfora
la alteración del orden habitual de las palabras=Hipérbaton
la unión de dos palabras de sentido opuesto como «silencio atronador»=Oxímoron
"""),
    ],
}


def subject_questions(topic, difficulty):
    # Diez pistas por bloque. Los niveles altos incluyen conceptos más avanzados.
    start = {"facil": 0, "medio": 2, "dificil": 5}[difficulty]
    questions = []
    for template, rows in BANKS[topic]:
        pairs = [row.split("=") for row in rows.strip().splitlines()]
        answers = [answer for _, answer in pairs]
        for clue, correct in pairs[start:start + 10]:
            options = random.sample([a for a in answers if a != correct], 3)
            options.insert(random.randrange(4), correct)
            questions.append({
                "topic": topic, "difficulty": difficulty,
                "question": template.format(clue),
                "options": dict(zip("ABCD", options)),
                "answer": "ABCD"[options.index(correct)],
            })
    random.shuffle(questions)
    return questions


def long_questions(topic, difficulty):
    from app import MATH_TOPIC, TOPICS, generate_math_questions

    import temas
    if topic in temas.TOPICS:
        return temas.classic(topic, LONG_QUESTION_COUNT, difficulty)
    if topic == LONG_TOPIC:
        return geography_questions(difficulty, LONG_QUESTION_COUNT)
    if topic == MATH_TOPIC:
        return generate_math_questions(LONG_QUESTION_COUNT, difficulty)
    if topic == "Mezcla general":
        questions = []
        for subject in TOPICS:
            if subject != topic:
                questions.extend(long_questions(subject, difficulty)[:10])
        random.shuffle(questions)
        return questions
    return subject_questions(topic, difficulty)
