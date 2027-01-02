<?php
/**
 * Worte ernster Meldungen: Tod, Unglück, Straftat, Krankheit, Abschiebung, Streit, Politik. Ein Foto mit Handy und
 * Kaffeebecher über „Familie muss Deutschland verlassen“ wäre schlimmer als eine ruhige Grafik.
 *
 * Dieselben Worte wie im Radar (news_radar/agents/factcheck.py: _SENSIBEL_RE, _HEIKEL_RE, _TAT_RE, Stand 2.1.2027),
 * „Eelam“ nur als „Tamil Eelam“, ohne die Worte für Parlament und Regierung (dafür gibt es das Foto vom Bundestag), dazu TAMIL_ERNST_BILD. Kommt dort etwas hinzu, hier nachtragen.
 *
 * @package Tamil
 */

defined( 'ABSPATH' ) || exit;

/** Ernst in jeder Rubrik. */
const TAMIL_ERNST = '/\b(?:'
	. 'gericht|gerichts\w*|'
	. '(?:amts|land|landes|oberlandes|ober|verwaltungs|bundes|straf|arbeits|sozial|familien|(?:bundes)?verfassungs|bundesverwaltungs|bezirks|kantons|schwur|jugend|appellations|menschenrechts)gericht\w*|'
	. 'urteil|anklage|angeklagt|prozess(?:e|beginn)?|strafprozess|polizei|festnahme|festgenommen|'
	. 'abschiebung(?:en)?|abgeschoben|asyl(?:antrag|verfahren|bewerber\w*)?|krieg(?:e|s)?|bürgerkrieg|anschlag|'
	. 'tot|tote[nr]?|tod(?:es)?|gestorben|verstorben|getötet|krebs|krankheit|suizid|missbrauch|minderjährig\w*|'
	. 'vergewaltig\w*|election|court|arrest(?:ed)?|killed|died|genozid\w*|völkermord\w*|genocide|'
	. 'mullivaikk?al\w*|maa?veerar\w*|heldengedenk\w*|massaker\w*|massacre|kriegsverbrech\w*|kriegsopfer\w*|'
	. 'folter(?:n|ung|opfer\w*)?|gefoltert\w*|ltte|tamil tigers|befreiungstiger\w*|\w*demonstration(?:en|szug)?|'
	. 'demonstrier\w*|protest(?:e|en|ier\w*|marsch|zug)?|kundgebung(?:en)?|totschlag\w*|erstochen\w*|'
	. 'niedergestochen\w*|messer(?:angriff|attacke|stecher|stich)\w*|leichnam\w*|todesopfer\w*|'
	. 'schwerverletzt\w*|verletzte[nr]?|verunglückt\w*|ertrunken\w*|ertrinkt|vermisst\w*|großbrand\w*|'
	. 'brandstiftung\w*|brand (?:im|in|bei|eines|des)|schlägerei\w*|häusliche[rn]? gewalt|gewalttat\w*|'
	. 'gewalttät\w*|übergriff\w*|razzia|razzien|hausdurchsuchung\w*|durchsuchung(?:en)?|untersuchungshaft|'
	. 'u-haft|haftbefehl\w*|haftstrafe\w*|verhaftet\w*|verhaftung\w*|verurteilt\w*|angeklagte[nr]?|'
	. 'staatsanwalt\w*|mutmaßlich\w*|mutmasslich\w*|tatverdächtig\w*|betrug|betrüger\w*|betrugs\w+|veruntreu\w*|'
	. 'schleuser\w*|vorwürfe gegen|insolvenz\w*|flüchtling\w*|geflüchtet\w*|ausgeschafft\w*|ausschaffung\w*|'
	. 'wegweisung\w*|ausreisepflicht\w*|muss ausreisen|müssen ausreisen|rassis\w+|antisemit\w*|extremis\w+|'
	. 'hetze|zwangs(?:heirat|ehe)\w*|beschneidung\w*|depression(?:en)?|suizid\w*|selbstmord\w*|'
	. 'staatspräsident\w*|bundespräsident\w*|nationalrat|nationalrät\w+|ständerat|ständerät\w+|stirbt|'
	. 'starb(?:en)?|sterben|verstirbt|erfror(?:en)?|erfriert|trauer\w*|trauert|nachruf\w*|beerdigung\w*|'
	. 'bestattung\w*|abschied von|babyleiche\w*|(?:verkehrs|arbeits|bade|auto|schwerer |tödlicher )unfall\w*|'
	. 'zusammenstoß\w*|zusammenstoss\w*|fahrerflucht|bewusstlos\w*|zusammengebrochen|bricht zusammen|'
	. 'kollabier\w*|abgestürzt|massenpanik|gedränge|großeinsatz\w*|notarzt\w*|rettungskräfte|'
	. 'feuerwehreinsatz\w*|erdrutsch\w*|erdbeben\w*|tsunami\w*|zyklon\w*|hochwasser\w*|überschwemmung\w*|'
	. 'flutkatastrophe\w*|naturkatastrophe\w*|unwetter\w*|diabetes|epidemie\w*|pandemie\w*|masern\w*|'
	. 'infektion\w*|infiziert\w*|impf(?:ung|pflicht|stoff)\w*|salmonell\w*|\w*vergiftung(?:en)?|rückruf\w*|'
	. 'heilmittel\w*|wundermittel\w*|arzneimittel\w*|medikament\w*|hungerstreik\w*|zollfahnd\w*|zollbeamt\w*|'
	. 'der zoll|zoll stellt|beschlagnahm\w*|sichergestellt\w*|schwarzarbeit\w*|zusammengeschlagen|'
	. '(?:bewusstlos|krankenhausreif) geschlagen|belästig\w*|mobbing|gemobbt\w*|obdachlos\w*|diskriminier\w*|'
	. 'approbation|zulassung (?:verliert|verloren|entzogen)|verliert (?:die )?(?:zulassung|approbation)|'
	. 'fristlos\w*|in der kritik|unter verdacht|steht in verdacht|klagen an|rechtsstreit\w*|'
	. 'nachbarschaftsstreit\w*|streiten (?:um|sich|vor)|lärmbeschwerde\w*|'
	. '(?:deutschland|österreich|die schweiz|das land) verlassen|duldung|aufenthaltserlaubnis entzogen|'
	. 'tamil eelam|'
	. 'kandidat(?:in|en|innen)? (?:für|zu)[mr]? (?:den |die |das )?\w*(?:rat|rats|tag|wahl|amt|parlament)|'
	. 'premierminister\w*|(?:sri lankas|indiens|sri-lankischer|sri lankischer) präsident\w*|'
	. 'präsident(?:in)? (?:von |aus )?(?:sri lanka|indien)\w*|dissanayake|kantonsr[aä]t\w*|gro(?:ss|ß)r[aä]t\w*|'
	. 'kandidier\w*|spitzenkandidat\w*|listenplatz|stichwahl\w*|'
	. 'in den (?:stadt|gemeinde|kreis|bezirks)rat gewählt|'
	. '(?:kommunal|gemeinde|gemeinderats|stadtrats|bürgermeister|oberbürgermeister|landrats|bezirks|integrationsrats|ausländerbeirats|europa|präsidentschafts|parlaments|nationalrats|regierungsrats)wahl\w*|'
	. 'glp|ertrank\w*|krebserkrank\w*|krebskrank\w*|an krebs|massengr[aä]b\w*|jugendamt\w*|inobhutnahme\w*|'
	. 'angefahren|suspendiert\w*|brandnacht|brandopfer\w*|beleidig\w*|zerstritten\w*|rücktritt\w*|ausreise|'
	. 'insolvent\w*|hygienem[aä]ng\w*|kasten(?:denken|wesen|system|diskriminierung)|referendum\w*|'
	. 'schwer(?:st)? verletzt\w*|hundebiss\w*|kinderarbeit|ausbeut\w*|ausgebeutet\w*|'
	. 'alkohol(?:sucht|iker\w*|problem\w*|missbrauch| in der| am steuer)|sexuell\w*|unterschlag\w*|demenz\w*|'
	. 'schlaganfall\w*|herzinfarkt\w*|zwangsräumung\w*|räumungsklage\w*|spaltung|arbeitsverbot\w*|lohnraub|'
	. 'dumpingl[oö]hn\w*|afd|cdu|csu|spd|fdp|svp|fpö|övp|spö|bjp|dmk|aiadmk|tvk'
	. ')\b/iu';

/** Ernst, in Kino und Entertainment aber übliche Handlung. */
const TAMIL_ERNST_TAT = '/\b(?:'
	. 'mord(?:e|es|fall|anklage|versuch|verdacht)?|ermordet\w*|mörder\w*|erschossen\w*|leiche[n]?|erpress\w*|'
	. 'menschenhandel\w*|drogen\w*|schutzgeld\w*|terror\w*|überfall(?:en)?|überfällt|raubüberf\w*|einbruch|'
	. 'einbrüche|leblos\w*|verschwunden\w*|entführ\w*|geisel\w*|explosion\w*|\w+explosion|'
	. 'bomben?(?:drohung|alarm|anschlag|fund|entschärfung)?|vergiftet\w*|ehrenmord\w*|amok\w*|obduktion\w*|'
	. 'stalk\w*|einbrecher\w*|eingebrochen|diebstahl\w*|gestohlen\w*|geldwäsche\w*|lebensgefahr\w*|'
	. '(?:fällt|fiel|stürzt|stürzte) (?:[\w()]+ ){0,4}(?:vom|aus|in die tiefe)'
	. ')\b/iu';

/** Tamil hängt Endungen an: Wortanfänge für Mullivaikkal, Völkermord, Heldengedenktag. */
const TAMIL_ERNST_TA = '/(?<![\x{0B80}-\x{0BFF}])(?:முள்ளிவாய்க்கா|இனப்படுகொலை|இனவழிப்பு|மாவீரர்|படுகொலை)/u';

/** Nur für die Bildwahl: Wortteile, die im Radar nicht sensibel sind, aber kein fröhliches Foto vertragen. */
const TAMIL_ERNST_BILD = '/\btöt|todes|unglück|feuer\b|\bbrand\b|anschlag|angriff|krieg|gewalt|verletzt|opfer|gedenk|\bkrank|seuche|virus|\bflut|abschieb|geschlossen|schließt|\btrennung|entlassen|(?:spiel|drogen|alkohol|online)sucht|suchtberat|suchthilfe/iu';

/**
 * Handelt der Text von etwas Ernstem?
 *
 * @param string $text Überschrift und Vorspann.
 * @param bool   $kino Beitrag über Film oder Serie: Mord und Entführung sind dort Handlung, keine Nachricht.
 */
function tamil_ernst( string $text, bool $kino = false ): bool {
	return preg_match( TAMIL_ERNST, $text ) || preg_match( TAMIL_ERNST_TA, $text )
		|| ( ! $kino && ( preg_match( TAMIL_ERNST_TAT, $text ) || preg_match( TAMIL_ERNST_BILD, $text ) ) );
}
