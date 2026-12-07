package tech.codeabsolute.curbcheck.domain

import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.collections.shouldHaveSize
import io.kotest.matchers.shouldBe

private val EXTRACT = """
POTEAU_ID_POT,POSITION_POP,PANNEAU_ID_PAN,DESCRIPTION_RPA,CODE_RPA,FLECHE_PAN,DESCRIPTION_REP,NOM_ARROND,Longitude,Latitude
41,7,1698179,\P EN TOUT TEMPS,SD-TT,2,Réel,Anjou,-73.54696,45.574396
41,6,1698180,\P 8h30-11h30 MERCREDI 1 AVRIL AU 1 DEC,SU-AE-A,0,Enlevé,Anjou,-73.54696,45.574396
42,1,1698181,P 15 min,SD-15,,Réel,,-73.6,45.6
43,1,1698182,\P 9h-23h,SU-X,3,Réel,Anjou,,
""".trim()

class SignalisationCsvParserTest : FreeSpec({

    "parse() keeps only Réel rows" {
        SignalisationCsvParser().parse(EXTRACT.byteInputStream()).panels shouldHaveSize 2
    }

    "parse() maps the panel text" {
        val panel = SignalisationCsvParser().parse(EXTRACT.byteInputStream()).panels.first()

        panel.text shouldBe "\\P EN TOUT TEMPS"
    }

    "parse() counts every CSV row it read" {
        SignalisationCsvParser().parse(EXTRACT.byteInputStream()).sourceRows shouldBe 4
    }

    "parse() drops rows without coordinates" {
        val panels = SignalisationCsvParser().parse(EXTRACT.byteInputStream()).panels

        panels.none { it.poleId == 43L } shouldBe true
    }
})
