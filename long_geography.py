"""Banco fijo de Geografía para el vídeo largo de YouTube.

Cada nivel tiene 50 preguntas distintas. El orden y la letra de la respuesta
se barajan al generar el vídeo.
"""

import random


LONG_TOPIC = "Geografía"
LONG_QUESTION_COUNT = 50


def _items(rows):
    questions = []
    for question, correct, wrong_a, wrong_b, wrong_c in rows:
        questions.append({
            "question": question,
            "correct": correct,
            "wrongs": (wrong_a, wrong_b, wrong_c),
        })
    return tuple(questions)


EASY = _items((
    ("¿Cuál es la capital de España?", "Madrid", "Barcelona", "Sevilla", "Valencia"),
    ("¿Cuál es la capital de Francia?", "París", "Lyon", "Marsella", "Niza"),
    ("¿Cuál es la capital de Portugal?", "Lisboa", "Oporto", "Coímbra", "Faro"),
    ("¿Cuál es la capital de Italia?", "Roma", "Milán", "Nápoles", "Turín"),
    ("¿Cuál es la capital de Alemania?", "Berlín", "Múnich", "Hamburgo", "Fráncfort"),
    ("¿Cuál es la capital de Japón?", "Tokio", "Osaka", "Kioto", "Hiroshima"),
    ("¿Cuál es la capital de México?", "Ciudad de México", "Guadalajara", "Monterrey", "Cancún"),
    ("¿Cuál es la capital de Argentina?", "Buenos Aires", "Córdoba", "Rosario", "Mendoza"),
    ("¿Cuál es la capital de Egipto?", "El Cairo", "Alejandría", "Luxor", "Asuán"),
    ("¿Cuál es el océano más grande?", "El Pacífico", "El Atlántico", "El Índico", "El Ártico"),
    ("¿Cuál es el continente más extenso?", "Asia", "África", "América", "Europa"),
    ("¿Cuál es la montaña más alta de la Tierra?", "El Everest", "El K2", "El Kilimanjaro", "El Mont Blanc"),
    ("¿Qué mar baña la costa este de España?", "El Mediterráneo", "El Cantábrico", "El Caribe", "El Rojo"),
    ("¿Qué mar baña la costa norte de España?", "El Cantábrico", "El Mediterráneo", "El Negro", "El Báltico"),
    ("¿Qué océano baña Galicia?", "El Atlántico", "El Índico", "El Pacífico", "El Ártico"),
    ("¿Qué estrecho separa España de Marruecos?", "El de Gibraltar", "El de Bering", "El de Magallanes", "El del Bósforo"),
    ("¿Qué cordillera separa España de Francia?", "Los Pirineos", "Los Alpes", "Los Andes", "El Cáucaso"),
    ("¿Cuál es el río más largo de la península ibérica?", "El Tajo", "El Ebro", "El Duero", "El Guadalquivir"),
    ("¿Cuál es el pico más alto de España?", "El Teide", "El Mulhacén", "El Aneto", "El Almanzor"),
    ("¿A qué país pertenecen las islas Canarias?", "A España", "A Portugal", "A Marruecos", "A Cabo Verde"),
    ("¿Cuál es la capital de Andalucía?", "Sevilla", "Málaga", "Granada", "Córdoba"),
    ("¿Cuál es la capital de Cataluña?", "Barcelona", "Tarragona", "Gerona", "Lérida"),
    ("¿Cuál es la capital de Galicia?", "Santiago de Compostela", "La Coruña", "Vigo", "Orense"),
    ("¿Cuál es la comunidad autónoma más extensa?", "Castilla y León", "Andalucía", "Castilla-La Mancha", "Aragón"),
    ("¿En qué continente está el desierto del Sáhara?", "En África", "En Asia", "En América", "En Oceanía"),
    ("¿Qué país tiene forma de bota?", "Italia", "Grecia", "España", "Portugal"),
    ("¿Cuál es el país más extenso del mundo?", "Rusia", "Canadá", "China", "Estados Unidos"),
    ("¿Cuál es la capital de China?", "Pekín", "Shanghái", "Cantón", "Hong Kong"),
    ("¿Cuál es la capital de Brasil?", "Brasilia", "Río de Janeiro", "São Paulo", "Salvador"),
    ("¿En qué continente están los Andes?", "En América", "En Europa", "En Asia", "En África"),
    ("¿Cuál es la capital de Marruecos?", "Rabat", "Casablanca", "Marrakech", "Fez"),
    ("¿Cuál es la capital de Grecia?", "Atenas", "Salónica", "Esparta", "Rodas"),
    ("¿Qué río pasa por París?", "El Sena", "El Támesis", "El Ródano", "El Danubio"),
    ("¿Qué río pasa por Londres?", "El Támesis", "El Sena", "El Tíber", "El Rin"),
    ("¿Cuál es la capital de Estados Unidos?", "Washington D. C.", "Nueva York", "Los Ángeles", "Chicago"),
    ("¿Cuál es la capital de Canadá?", "Ottawa", "Toronto", "Montreal", "Vancouver"),
    ("¿A qué país pertenece Groenlandia?", "A Dinamarca", "A Noruega", "A Canadá", "A Islandia"),
    ("¿Cuál es la isla más grande del mundo?", "Groenlandia", "Madagascar", "Nueva Guinea", "Borneo"),
    ("¿Qué línea divide los hemisferios norte y sur?", "El ecuador", "El meridiano de Greenwich", "El trópico de Cáncer", "El círculo polar ártico"),
    ("¿Cuál es la capital de Perú?", "Lima", "Cuzco", "Arequipa", "Trujillo"),
    ("¿Cuál es la capital de Colombia?", "Bogotá", "Medellín", "Cali", "Cartagena"),
    ("¿Cuál es la capital de Chile?", "Santiago", "Valparaíso", "Concepción", "Antofagasta"),
    ("¿En qué país está la torre Eiffel?", "En Francia", "En Italia", "En Bélgica", "En Suiza"),
    ("¿Qué océano baña la costa oeste de América?", "El Pacífico", "El Atlántico", "El Índico", "El Ártico"),
    ("¿Cuál es la capital de Noruega?", "Oslo", "Bergen", "Estocolmo", "Copenhague"),
    ("¿Cuál es la capital de Suecia?", "Estocolmo", "Gotemburgo", "Oslo", "Helsinki"),
    ("¿A qué país pertenecen las islas Baleares?", "A España", "A Italia", "A Francia", "A Grecia"),
    ("¿Cuál es la capital del País Vasco?", "Vitoria-Gasteiz", "Bilbao", "San Sebastián", "Pamplona"),
    ("¿Qué río desemboca en Lisboa?", "El Tajo", "El Duero", "El Ebro", "El Miño"),
    ("¿Qué mar separa Europa de África?", "El Mediterráneo", "El Báltico", "El Caspio", "El del Norte"),
))

MEDIUM = _items((
    ("¿Cuál es la capital de Australia?", "Canberra", "Sídney", "Melbourne", "Perth"),
    ("¿Cuál es la capital de Turquía?", "Ankara", "Estambul", "Esmirna", "Antalya"),
    ("¿Cuál es la capital de Suiza?", "Berna", "Zúrich", "Ginebra", "Basilea"),
    ("¿Cuál es la capital de Nueva Zelanda?", "Wellington", "Auckland", "Christchurch", "Queenstown"),
    ("¿Cuál es la montaña más alta de Europa?", "El Elbrús", "El Mont Blanc", "El Aneto", "El Matterhorn"),
    ("¿Cuál es el lago más profundo del mundo?", "El Baikal", "El Tanganica", "El Superior", "El Victoria"),
    ("¿Cuál es el lago más extenso del mundo?", "El mar Caspio", "El Superior", "El Victoria", "El Baikal"),
    ("¿Qué canal une el Atlántico y el Pacífico?", "El de Panamá", "El de Suez", "El de Corinto", "El de Kiel"),
    ("¿Qué canal une el Mediterráneo y el mar Rojo?", "El de Suez", "El de Panamá", "El de Corinto", "El de la Mancha"),
    ("¿Qué río europeo atraviesa más países?", "El Danubio", "El Rin", "El Tajo", "El Ródano"),
    ("¿En qué mar desemboca el Danubio?", "En el mar Negro", "En el Mediterráneo", "En el Báltico", "En el Caspio"),
    ("¿Qué estrecho une el mar Negro y el de Mármara?", "El Bósforo", "Los Dardanelos", "El de Gibraltar", "El de Ormuz"),
    ("¿Qué país rodea por completo a Lesoto?", "Sudáfrica", "Namibia", "Botsuana", "Zimbabue"),
    ("¿Cuál es el desierto cálido más grande?", "El Sáhara", "El Gobi", "El Atacama", "El Kalahari"),
    ("¿Cuál es el desierto no polar más seco?", "El Atacama", "El Sáhara", "El Gobi", "El Namib"),
    ("¿En qué país está el Kilimanjaro?", "En Tanzania", "En Kenia", "En Etiopía", "En Uganda"),
    ("¿Qué isla del Mediterráneo es la más extensa?", "Sicilia", "Cerdeña", "Chipre", "Creta"),
    ("¿Cuál es la isla española más extensa?", "Mallorca", "Tenerife", "Gran Canaria", "Ibiza"),
    ("¿Qué río es el más largo que solo recorre España?", "El Ebro", "El Tajo", "El Duero", "El Guadiana"),
    ("¿Cuál es el pico más alto de la península ibérica?", "El Mulhacén", "El Teide", "El Aneto", "El Moncayo"),
    ("¿Cuál es el pico más alto de los Pirineos?", "El Aneto", "El Mulhacén", "El Veleta", "El Posets"),
    ("¿Qué país solo tiene frontera terrestre con España?", "Portugal", "Francia", "Andorra", "Marruecos"),
    ("¿Dónde está la sede del Gobierno de Países Bajos?", "En La Haya", "En Ámsterdam", "En Róterdam", "En Utrecht"),
    ("¿Cuál es la capital constitucional de Bolivia?", "Sucre", "La Paz", "Santa Cruz", "Cochabamba"),
    ("¿Qué mar no tiene costas?", "El de los Sargazos", "El Rojo", "El Muerto", "El de Aral"),
    ("¿En qué país está la mayor parte de la Amazonia?", "En Brasil", "En Perú", "En Colombia", "En Ecuador"),
    ("¿Qué cordillera recorre el oeste de América del Sur?", "Los Andes", "Las Rocosas", "Los Apalaches", "El Atlas"),
    ("¿Qué línea pasa por Greenwich?", "El meridiano cero", "El ecuador", "El trópico de Capricornio", "El círculo polar antártico"),
    ("¿Qué océano baña la costa de Perú?", "El Pacífico", "El Atlántico", "El Índico", "El Ártico"),
    ("¿En qué país está el salar de Uyuni?", "En Bolivia", "En Chile", "En Perú", "En Argentina"),
    ("¿Qué río pasa por Bagdad?", "El Tigris", "El Éufrates", "El Nilo", "El Jordán"),
    ("¿Cuál es la capital de Nigeria?", "Abuya", "Lagos", "Kano", "Ibadán"),
    ("¿Qué estrecho separa Asia de América?", "El de Bering", "El de Gibraltar", "El de Ormuz", "El de Malaca"),
    ("¿En qué país está el Vaticano?", "En Italia", "En Francia", "En España", "En Suiza"),
    ("¿Qué país está rodeado casi por completo por Senegal?", "Gambia", "Guinea", "Liberia", "Togo"),
    ("¿Cuál es la capital de Corea del Sur?", "Seúl", "Busan", "Pionyang", "Incheon"),
    ("¿Cuál es la capital de Vietnam?", "Hanói", "Ciudad Ho Chi Minh", "Da Nang", "Hué"),
    ("¿Qué mar baña la costa de Barcelona?", "El Mediterráneo", "El Cantábrico", "El Atlántico", "El Negro"),
    ("¿Qué sistema separa la Meseta norte y la sur?", "El Sistema Central", "Los Pirineos", "El Sistema Ibérico", "La Cordillera Cantábrica"),
    ("¿En qué océano están las islas Canarias?", "En el Atlántico", "En el Mediterráneo", "En el Índico", "En el Pacífico"),
    ("¿Qué cataratas comparten Zambia y Zimbabue?", "Las Victoria", "Las de Iguazú", "Las del Niágara", "El salto Ángel"),
    ("¿En qué país está el salto Ángel?", "En Venezuela", "En Brasil", "En Colombia", "En Guyana"),
    ("¿Qué río separa parte de España y Portugal?", "El Miño", "El Ebro", "El Júcar", "El Segura"),
    ("¿Cuál es la capital de Irlanda?", "Dublín", "Belfast", "Cork", "Galway"),
    ("¿Cuál es la capital de Escocia?", "Edimburgo", "Glasgow", "Aberdeen", "Inverness"),
    ("¿Qué península comparten España y Portugal?", "La ibérica", "La itálica", "La balcánica", "La escandinava"),
    ("¿Cuál es el archipiélago español más extenso?", "Las Canarias", "Las Baleares", "Las Cíes", "Las Columbretes"),
    ("¿Qué corriente suaviza el clima del oeste de Europa?", "La del Golfo", "La de Humboldt", "La de Canarias", "La de Benguela"),
    ("¿Cuál es la capital de Finlandia?", "Helsinki", "Turku", "Tampere", "Rovaniemi"),
    ("¿En qué país está el monte Fuji?", "En Japón", "En China", "En Corea del Sur", "En Mongolia"),
))

HARD = _items((
    ("¿Cuál de estos países es doblemente sin litoral?", "Uzbekistán", "Bolivia", "Paraguay", "Mongolia"),
    ("¿Qué país europeo es doblemente sin litoral?", "Liechtenstein", "Suiza", "Austria", "Serbia"),
    ("¿Cuál es el punto más occidental de la España peninsular?", "El cabo Touriñán", "El cabo Finisterre", "El cabo de Gata", "La estaca de Bares"),
    ("¿Cuál es el punto más meridional de la España peninsular?", "La punta de Tarifa", "El cabo de Gata", "La punta de la Restinga", "El cabo de Palos"),
    ("¿Cuál es el punto más oriental de la España peninsular?", "El cabo de Creus", "El cabo de la Nao", "El delta del Ebro", "El cabo de Palos"),
    ("¿Cuál es el punto más septentrional de la España peninsular?", "La estaca de Bares", "El cabo de Peñas", "El cabo Ortegal", "El cabo de Creus"),
    ("¿Qué río cruza el ecuador dos veces?", "El Congo", "El Nilo", "El Amazonas", "El Níger"),
    ("¿En qué cordillera está el K2?", "En el Karakórum", "En el Himalaya", "En el Hindú Kush", "En el Pamir"),
    ("¿Qué país tiene más husos si se cuentan sus territorios?", "Francia", "Rusia", "Estados Unidos", "China"),
    ("¿Qué país se extiende por los cuatro hemisferios?", "Kiribati", "Indonesia", "Ecuador", "Fiyi"),
    ("¿Cuál es la capital oficial de Costa de Marfil?", "Yamusukro", "Abián", "Uagadugú", "Dakar"),
    ("¿Cuál es la capital de Myanmar?", "Naipyidó", "Rangún", "Mandalay", "Bangkok"),
    ("¿Cuál es la capital de Kazajistán?", "Astaná", "Almaty", "Taskent", "Biskek"),
    ("¿Cuál es la capital oficial de Tanzania?", "Dodoma", "Dar es Salam", "Arusha", "Nairobi"),
    ("¿Dónde está la sede del Gobierno de Bolivia?", "En La Paz", "En Sucre", "En Santa Cruz", "En Cochabamba"),
    ("¿Cuál es la capital administrativa de Sudáfrica?", "Pretoria", "Ciudad del Cabo", "Bloemfontein", "Johannesburgo"),
    ("¿Cuál es el punto terrestre más bajo?", "La orilla del mar Muerto", "El valle de la Muerte", "La depresión de Qattara", "El lago Assal"),
    ("¿Qué fosa oceánica es la más profunda?", "La de las Marianas", "La de Tonga", "La de Puerto Rico", "La de Java"),
    ("¿Cuál es la montaña más alta de América?", "El Aconcagua", "El Denali", "El Chimborazo", "El Huascarán"),
    ("¿Cuál es la montaña más alta de América del Norte?", "El Denali", "El Aconcagua", "El monte Logan", "El pico de Orizaba"),
    ("¿Cuál es la cumbre más alta de Oceanía?", "El Puncak Jaya", "El monte Kosciuszko", "El monte Cook", "El Mauna Kea"),
    ("¿Cuál es el desierto más extenso del planeta?", "El de la Antártida", "El Sáhara", "El Ártico", "El Gobi"),
    ("¿Qué lago contiene más agua dulce?", "El Baikal", "El Superior", "El Tanganica", "El Victoria"),
    ("¿Cuál es el río más largo de Europa?", "El Volga", "El Danubio", "El Rin", "El Dniéper"),
    ("¿En qué país nace el Volga?", "En Rusia", "En Ucrania", "En Kazajistán", "En Georgia"),
    ("¿Qué estrecho une el golfo Pérsico y el de Omán?", "El de Ormuz", "El de Malaca", "El de Bab el-Mandeb", "El de Gibraltar"),
    ("¿Qué estrecho separa Malaca de Sumatra?", "El de Malaca", "El de la Sonda", "El de Torres", "El de Lombok"),
    ("¿Qué paso separa América del Sur de la Antártida?", "El paso de Drake", "El estrecho de Magallanes", "El estrecho de Bering", "El canal de Beagle"),
    ("¿En qué país está el estrecho de Magallanes?", "En Chile", "En Argentina", "En Sudáfrica", "En Australia"),
    ("¿Qué meridiano atraviesa España?", "El de Greenwich", "El meridiano 180", "El de París", "El antimeridiano"),
    ("¿Cruza el trópico de Cáncer la España peninsular?", "No", "Sí, por Andalucía", "Sí, por Murcia", "Sí, por Extremadura"),
    ("¿Entre qué placas está Islandia?", "La euroasiática y la norteamericana", "La africana y la euroasiática", "La del Pacífico y la norteamericana", "La arábiga y la africana"),
    ("¿Qué territorio danés está en América?", "Groenlandia", "Las islas Feroe", "Svalbard", "Islandia"),
    ("¿Qué capital administrativa está a mayor altitud?", "La Paz", "Quito", "Adís Abeba", "Katmandú"),
    ("¿Cuál es la capital de Castilla-La Mancha?", "Toledo", "Albacete", "Ciudad Real", "Guadalajara"),
    ("¿Cuál es la capital de Aragón?", "Zaragoza", "Huesca", "Teruel", "Pamplona"),
    ("¿Cuál es la capital de Extremadura?", "Mérida", "Badajoz", "Cáceres", "Plasencia"),
    ("¿Cuál es la capital de Navarra?", "Pamplona", "Logroño", "Vitoria-Gasteiz", "San Sebastián"),
    ("¿Qué sierra forma parte del Sistema Central?", "Gredos", "Sierra Nevada", "Los Picos de Europa", "El Moncayo"),
    ("¿Dónde desemboca el Guadalquivir?", "En el Atlántico", "En el Mediterráneo", "En el Cantábrico", "En el mar Negro"),
    ("¿Dónde desemboca el Ebro?", "En el Mediterráneo", "En el Atlántico", "En el Cantábrico", "En el mar Negro"),
    ("¿Qué país pirenaico limita con España y Francia?", "Andorra", "Mónaco", "Suiza", "Italia"),
    ("¿A qué país pertenece Ceuta?", "A España", "A Marruecos", "A Portugal", "A Francia"),
    ("¿A qué país pertenece Gibraltar?", "Al Reino Unido", "A España", "A Portugal", "A Marruecos"),
    ("¿Qué ciudad española está en África junto con Ceuta?", "Melilla", "Algeciras", "Cádiz", "Tarifa"),
    ("¿Cuál es el país más poblado del mundo?", "La India", "China", "Estados Unidos", "Indonesia"),
    ("¿Cuál es el país más pequeño del mundo?", "El Vaticano", "Mónaco", "San Marino", "Nauru"),
    ("¿Qué país tiene mayor densidad de población?", "Mónaco", "Bangladés", "Singapur", "Malta"),
    ("¿Qué lago dulce tiene más superficie?", "El Superior", "El Victoria", "El Hurón", "El Baikal"),
    ("¿Entre qué países están las cataratas del Iguazú?", "Argentina y Brasil", "Paraguay y Brasil", "Uruguay y Argentina", "Bolivia y Brasil"),
))


BANKS = {"facil": EASY, "medio": MEDIUM, "dificil": HARD}


def geography_questions(difficulty="medio", count=LONG_QUESTION_COUNT):
    if difficulty not in BANKS:
        raise ValueError("La dificultad seleccionada no es válida.")
    pool = BANKS[difficulty]
    if count > len(pool):
        raise ValueError("No hay suficientes preguntas de Geografía para este vídeo.")
    chosen = random.sample(pool, count)
    questions = []
    for item in chosen:
        values = [item["correct"], *item["wrongs"]]
        random.shuffle(values)
        answer = "ABCD"[values.index(item["correct"])]
        questions.append({
            "topic": LONG_TOPIC,
            "question": item["question"],
            "options": {letter: value for letter, value in zip("ABCD", values)},
            "answer": answer,
            "difficulty": difficulty,
            "type": "largo",
        })
    return questions
