/**
 * Kinoliste im Beitragseditor: zeigt beim Tippen, was gelesen wurde und welche Zeile nicht stimmt. Gelesen wird in
 * includes/kinoliste.php, damit Vorschau und Speichern dasselbe verstehen.
 */
( function () {
	'use strict';
	const start = () => {
		const kasten = document.getElementById( 'tamil-kinoliste' );
		const feld = document.getElementById( 'tamil-kino-zeilen' );
		const stand = document.getElementById( 'tamil-kino-stand' );
		if ( ! kasten || ! feld || ! stand ) {
			return;
		}
		let warten = 0;
		let lauf = 0;
		const pruefen = () => {
			const nr = ++lauf;
			if ( ! feld.value.trim() ) {
				stand.textContent = '';
				return;
			}
			wp.apiFetch( { path: '/tamil-site/v1/kinoliste/' + kasten.dataset.post, method: 'POST', data: { zeilen: feld.value } } )
				.then( ( r ) => {
					if ( nr !== lauf ) {
						return;
					}
					stand.textContent = r.text;
					if ( r.offen.length ) {
						const fehler = document.createElement( 'span' );
						fehler.style.cssText = 'display:block;color:#b32d2e;white-space:pre-wrap';
						fehler.textContent = window.tamilSiteKino.offen + '\n' + r.offen.join( '\n' );
						stand.append( fehler );
					}
				} )
				.catch( () => {} ); // ohne Antwort bleibt der letzte Stand stehen
		};
		feld.addEventListener( 'input', () => {
			clearTimeout( warten );
			warten = setTimeout( pruefen, 500 );
		} );
		pruefen();
	};
	if ( document.readyState === 'loading' ) {
		document.addEventListener( 'DOMContentLoaded', start );
	} else {
		start();
	}
} )();
