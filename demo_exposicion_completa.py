"""
demo_exposicion_completa.py
Script de demostración integral del Compilador StatQL para exposición:
Parte 1: Flujo completo de compilación paso a paso usando 'samples/ejemplo2_analisis_datos.statql'
         y 'samples/estudiantes.csv':
         - Código fuente
         - Análisis Léxico (clasificación de palabras reservadas vs identificadores y flujo de tokens)
         - Análisis Sintáctico (AST crudo antes del tipado)
         - Análisis Semántico (esquema CSV, Tabla de Símbolos, Tabla de Direcciones Simbólicas y AST tipado)
         - Código Intermedio (Cuádruplos 3AC originales)
         - Optimización (Cuádruplos optimizados y métricas)
         - Código Objeto (Asignación de registros y Ensamblador x86 NASM)
Parte 2: Demostración controlada de errores Léxicos, Sintácticos y Semánticos.
"""

import os
from statql import (
    Lexer,
    LexerError,
    Parser,
    ParserError,
    SemanticAnalyzer,
    SemanticError,
    IntermediateCodeGenerator,
    QuadrupleOptimizer,
    ObjectCodeGenerator,
)
from statql.lexer import RESERVED_WORDS, TokenType


def separador(titulo: str) -> None:
    print("\n" + "=" * 90)
    print(f"  {titulo}")
    print("=" * 90)


def mostrar_flujo_completo(archivo_statql: str = "ejemplo2_analisis_datos.statql") -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    ruta_samples = os.path.join(base_dir, "samples")
    ruta_archivo = os.path.join(ruta_samples, archivo_statql)

    with open(ruta_archivo, "r", encoding="utf-8") as f:
        codigo = f.read()

    # ------------------------------------------------------------------
    # 0. CÓDIGO FUENTE
    # ------------------------------------------------------------------
    separador(f"0. CÓDIGO FUENTE ({archivo_statql})")
    for i, linea in enumerate(codigo.splitlines(), start=1):
        print(f"  {i:02d} | {linea}")

    # ------------------------------------------------------------------
    # 1. ANÁLISIS LÉXICO (Tokenización e identificación de palabras reservadas)
    # ------------------------------------------------------------------
    separador("1. ANÁLISIS LÉXICO (Lexer: Palabras Reservadas, Identificadores y Tokens)")
    tokens = Lexer(codigo).tokenize()

    palabras_reservadas = []
    identificadores = []
    for tok in tokens:
        if tok.type in (TokenType.NL, TokenType.EOF):
            continue
        if isinstance(tok.value, str) and tok.value in RESERVED_WORDS and tok.type == RESERVED_WORDS[tok.value]:
            if tok.value not in palabras_reservadas:
                palabras_reservadas.append(tok.value)
        elif tok.type == TokenType.ID:
            if tok.value not in identificadores:
                identificadores.append(tok.value)

    print(f"Palabras reservadas detectadas ({len(palabras_reservadas)}): {', '.join(palabras_reservadas)}")
    print(f"Identificadores detectados     ({len(identificadores)}): {', '.join(identificadores)}")
    print("\nFlujo completo de tokens:")
    for idx, tok in enumerate(tokens):
        if tok.type == TokenType.NL:
            print(f"  [{idx:02d}] NL (salto de línea) @ L{tok.line}:C{tok.column}")
        else:
            categoria = "RESERVADA" if (isinstance(tok.value, str) and tok.value in RESERVED_WORDS and tok.type == RESERVED_WORDS[tok.value]) else tok.type.name
            print(f"  [{idx:02d}] {categoria:<14} valor={tok.value!r:<48} @ L{tok.line}:C{tok.column}")

    # ------------------------------------------------------------------
    # 2. ANÁLISIS SINTÁCTICO (Construcción del AST base)
    # ------------------------------------------------------------------
    separador("2. ANÁLISIS SINTÁCTICO (Parser EBNF: AST Base sin anotar)")
    ast = Parser(tokens).parse()
    print(ast.pretty_format())

    # ------------------------------------------------------------------
    # 3. ANÁLISIS SEMÁNTICO (CSV, Ámbitos, Tipos, Direcciones y AST Tipado)
    # ------------------------------------------------------------------
    separador("3. ANÁLISIS SEMÁNTICO (Esquema CSV, Tabla de Símbolos, Memoria y AST Tipado)")
    analyzer = SemanticAnalyzer(base_dir=ruta_samples)
    symbol_table = analyzer.analyze(ast)

    print(">> 3.1 Tabla de Símbolos Jerárquica y Esquema CSV inferido:")
    print(symbol_table.pretty_format())

    print(">> 3.2 Tabla de Direcciones Simbólicas / Referencias (Memoria Simbólica):")
    print(analyzer.reference_table.pretty_format())

    print("\n>> 3.3 AST Tipado y Decorado tras Análisis Semántico:")
    print(ast.pretty_format())

    # ------------------------------------------------------------------
    # 4. CÓDIGO INTERMEDIO (Módulo 2 - Cuádruplos 3AC)
    # ------------------------------------------------------------------
    separador("4. GENERACIÓN DE CÓDIGO INTERMEDIO (Módulo 2: Cuádruplos 3AC)")
    ir_gen = IntermediateCodeGenerator(analyzer.get_intermediate_code_context())
    ir_gen.generate()
    print(ir_gen.pretty_format())

    # ------------------------------------------------------------------
    # 5. OPTIMIZACIÓN (Módulo 3 - Optimizador Multipasada)
    # ------------------------------------------------------------------
    separador("5. OPTIMIZACIÓN DE CUÁDRUPLOS (Módulo 3)")
    optimizer = QuadrupleOptimizer(
        ir_gen.get_optimizer_input_context(),
        analyzer.get_optimization_context()
    )
    optimizer.optimize()
    print(optimizer.pretty_format())
    print(
        f"\nMétricas: {optimizer.stats.initial_quadruples} -> {optimizer.stats.final_quadruples} cuádruplas "
        f"(Reducción: {optimizer.stats.reduction_percentage}%, Pasadas: {optimizer.stats.passes_executed})"
    )

    # ------------------------------------------------------------------
    # 6. CÓDIGO OBJETO (Módulo 4 - Registros y Ensamblador x86 NASM)
    # ------------------------------------------------------------------
    separador("6. GENERACIÓN DE CÓDIGO OBJETO (Módulo 4: Registros y Ensamblador NASM)")
    codegen = ObjectCodeGenerator(optimizer.get_codegen_input_context())
    asm_code = codegen.generate()
    print(codegen.format_register_report())
    print("\nEnsamblador x86 NASM generado:")
    print(asm_code)


def probar_caso_error(titulo: str, codigo: str, base_dir: str) -> None:
    print(f"\n--- {titulo} ---")
    print("Código evaluado:")
    for linea in codigo.strip().splitlines():
        print(f"    {linea}")
    try:
        tokens = Lexer(codigo).tokenize()
        ast = Parser(tokens).parse()
        analyzer = SemanticAnalyzer(base_dir=base_dir)
        analyzer.analyze(ast)
        print("Resultado inesperado: NO lanzó error.")
    except LexerError as e:
        print(f"-> [ERROR LÉXICO DETECTADO] {e}")
    except ParserError as e:
        print(f"-> [ERROR SINTÁCTICO DETECTADO] {e}")
    except SemanticError as e:
        print(f"-> [ERROR SEMÁNTICO DETECTADO] {e}")


def demostrar_errores() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    ruta_samples = os.path.join(base_dir, "samples")

    separador("7. DEMOSTRACIÓN DE DETECCIÓN DE ERRORES (LÉXICOS, SINTÁCTICOS Y SEMÁNTICOS)")

    casos = [
        (
            "Caso A: Error Léxico (Carácter inválido '@' no reconocido por el alfabeto)",
            "entero edad @ 20\n",
        ),
        (
            "Caso B: Error Léxico (Cadena literal sin cerrar)",
            'texto saludo = "Hola mundo\n',
        ),
        (
            "Caso C: Error Sintáctico (Falta paréntesis de cierre en estructura 'si')",
            "entero x = 5\nsi (x > 0 {\n    mostrar x\n}\n",
        ),
        (
            "Caso D: Error Sintáctico (Sentencia incompleta / falta valor tras '=')",
            "entero x =\n",
        ),
        (
            "Caso E: Error Semántico [SEM_001] (Variable no declarada)",
            "total = 100\n",
        ),
        (
            "Caso F: Error Semántico [SEM_002] (Redeclaración en el mismo ámbito)",
            "entero a = 1\nentero a = 2\n",
        ),
        (
            "Caso G: Error Semántico [SEM_003] (Incompatibilidad de tipos en operación aritmética)",
            'texto msg = "Hola"\nentero r = msg - 5\n',
        ),
        (
            "Caso H: Error Semántico [SEM_004] (Democión implícita prohibida decimal -> entero)",
            "entero x = 3.1416\n",
        ),
        (
            "Caso I: Error Semántico [SEM_005] (Columna inexistente en el esquema CSV)",
            'cargar "estudiantes.csv" como datos\npara cada fila en datos {\n    mostrar fila.salario\n}\n',
        ),
        (
            "Caso J: Error Semántico [SEM_006] (Condición no booleana en 'si')",
            "entero edad = 18\nsi (edad) {\n    mostrar edad\n}\n",
        ),
        (
            "Caso K: Error Semántico [SEM_001] (Variable fuera de alcance: declarada en 'sino' o iterador de bucle)",
            'cargar "estudiantes.csv" como datos\npara cada alumno en datos {\n    mostrar alumno.nombre\n}\nmostrar alumno\n',
        ),
        (
            "Caso L: Error Semántico [SEM_007] (Reasignación prohibida de objeto protegido 'tabla')",
            'cargar "estudiantes.csv" como datos\ndatos = 10\n',
        ),
        (
            "Caso M: Error Semántico [SEM_008] (Archivo CSV inexistente)",
            'cargar "inexistente.csv" como tabla_x\n',
        ),
    ]

    for titulo, codigo in casos:
        probar_caso_error(titulo, codigo, ruta_samples)


if __name__ == "__main__":
    mostrar_flujo_completo("ejemplo2_analisis_datos.statql")
    demostrar_errores()
