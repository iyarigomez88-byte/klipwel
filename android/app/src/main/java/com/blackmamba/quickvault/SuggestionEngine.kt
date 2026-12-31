package com.blackmamba.quickvault

/** Small immutable offline Spanish lexicon. No personalized learning or cloud. */
object SuggestionEngine {
    private val words = listOf("hola","gracias","perfecto","buenos","buenas","buen","días","tardes","noches",
        "cómo","como","estás","esta","estoy","espero","muchas","mucho","también","todo","todos","vamos","vale",
        "sí","no","por","favor","porque","para","puedo","puedes","podemos","quiero","queremos","necesito",
        "necesitamos","ahora","mañana","hoy","después","antes","entonces","listo","claro","genial","excelente",
        "hablar","hacer","hecho","he","has","hay","hasta","amigo","amiga","familia","proyecto","programa",
        "programación","código","comando","archivo","carpeta","teclado","historial","nota","notas","texto",
        "música","trabajo","tiempo","revisar","guardar","enviar","mensaje","resultado","prueba","correcto",
        "confirmar","continuar","cambiar","crear","abrir","cerrar","esto","ese","esa","aquí","allá","donde",
        "dónde","cuándo","cuando","muchísimo","mejor","importante","respecto","sobre","bien","muy","con",
        "sin","otro","otra","una","uno","para","que","qué","quien","quién","bueno","buenísima","seguro",
        "básico","necesario","actualizar","optimizar")
    private val prefixRegex = Regex("""[\p{L}]+$""")
    fun prefix(before: String): String = prefixRegex.find(before.takeLast(48))?.value.orEmpty()
    fun suggest(before: String): List<String> {
        val p = prefix(before)
        if (p.isEmpty()) return listOf("Hola","Gracias","Perfecto")
        return words.asSequence().distinct().filter { it.startsWith(p, ignoreCase=true) && it.length >= p.length }
            .take(3).map { if (p.first().isUpperCase()) it.replaceFirstChar { ch -> ch.uppercase() } else it }.toList()
    }
    /** Completion appends a suffix only, avoiding deleting prior user text. */
    fun completion(before: String, candidate: String): String? {
        val p = prefix(before)
        if (p.isEmpty()) return "$candidate "
        if (!candidate.startsWith(p, ignoreCase=true)) return null
        return candidate.drop(p.length) + " "
    }
}
