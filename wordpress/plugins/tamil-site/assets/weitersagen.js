/**
 * Seite „Weitersagen“ (includes/weitersagen.php): Texte kopieren, Bilder für Instagram und WhatsApp-Status zeichnen und
 * herunterladen. Alles geschieht im Browser.
 */
( function () {
	'use strict';
	const t = window.tamilWeitersagen;
	if ( ! t ) {
		return;
	}
	document.querySelectorAll( '[data-kopiere]' ).forEach( ( knopf ) => {
		knopf.addEventListener( 'click', () => {
			const feld = document.getElementById( knopf.dataset.kopiere );
			const fertig = () => {
				const alt = knopf.textContent;
				knopf.textContent = t.kopiert;
				setTimeout( () => ( knopf.textContent = alt ), 1600 );
			};
			if ( navigator.clipboard ) {
				navigator.clipboard.writeText( feld.value ).then( fertig, () => feld.select() );
			} else { // ohne https gibt es keine Zwischenablage: markieren, damit Strg+C reicht
				feld.select();
			}
		} );
	} );

	const flaechen = [ ...document.querySelectorAll( 'canvas[data-format]' ) ];
	if ( ! flaechen.length ) {
		return;
	}
	const bild = ( url ) => new Promise( ( gut, schlecht ) => {
		const i = new Image();
		i.onload = () => gut( i );
		i.onerror = schlecht;
		i.src = url;
	} );
	const SCHRIFT = '"Tamil Bild", "Tamil Bild Ta", sans-serif';

	function umbrechen( c, text, breite ) {
		const zeilen = [];
		let zeile = '';
		text.split( /\s+/ ).forEach( ( wort ) => {
			const neu = zeile ? zeile + ' ' + wort : wort;
			if ( zeile && c.measureText( neu ).width > breite ) {
				zeilen.push( zeile );
				zeile = wort;
			} else {
				zeile = neu;
			}
		} );
		return zeile ? zeilen.concat( zeile ) : zeilen;
	}

	function zeichnen( flaeche, foto, logo, signet ) {
		const c = flaeche.getContext( '2d' );
		const B = flaeche.width, H = flaeche.height, rand = 72;
		const story = flaeche.dataset.format === 'story';
		const unten = story ? 250 : 0; // in der Story liegen dort die Bedienelemente der App
		const leiste = 128;

		// Foto flächig; der Ausschnitt folgt der Wahl im Editor, sonst etwas über der Mitte (Gesichter)
		const [ fx, fy ] = ( t.fokus || '50 35' ).split( ' ' ).map( ( n ) => n / 100 );
		c.fillStyle = '#000000';
		c.fillRect( 0, 0, B, H );
		const breit = foto.naturalWidth / foto.naturalHeight > 2.2; // Logos und Banner ganz zeigen statt anschneiden
		const mass = breit ? B / foto.naturalWidth : Math.max( B / foto.naturalWidth, ( H - unten - leiste ) / foto.naturalHeight );
		const fb = foto.naturalWidth * mass, fh = foto.naturalHeight * mass;
		c.drawImage( foto, ( B - fb ) * fx, ( H - unten - leiste - fh ) * fy, fb, fh );

		// Überschrift: so groß, wie sie in höchstens sechs Zeilen passt
		let groesse = 84, zeilen;
		do {
			groesse -= 4;
			c.font = '700 ' + groesse + 'px ' + SCHRIFT;
			zeilen = umbrechen( c, t.titel, B - 2 * rand );
		} while ( groesse > 44 && ( zeilen.length > 6 || zeilen.some( ( z ) => c.measureText( z ).width > B - 2 * rand ) ) );
		c.font = '400 34px ' + SCHRIFT;
		const termin = t.zeile ? umbrechen( c, t.zeile, B - 2 * rand ).slice( 0, 2 ) : [];
		const hoch = groesse * 1.14;
		const fuss = H - unten - leiste;
		const textHoehe = ( t.dach ? 62 : 0 ) + zeilen.length * hoch + termin.length * 46 + ( t.nachweis ? 52 : 0 ) + 56;
		const oben = fuss - textHoehe;

		const verlauf = c.createLinearGradient( 0, oben - 220, 0, fuss );
		verlauf.addColorStop( 0, 'rgba(0,0,0,0)' );
		verlauf.addColorStop( 0.4, 'rgba(0,0,0,0.66)' );
		verlauf.addColorStop( 1, 'rgba(0,0,0,0.88)' );
		c.fillStyle = verlauf;
		c.fillRect( 0, oben - 220, B, fuss - oben + 220 );
		c.fillStyle = '#B52224';
		c.fillRect( 0, fuss, B, H - fuss );

		c.textBaseline = 'alphabetic';
		c.fillStyle = '#FFFFFF';
		let y = oben;
		if ( t.dach ) {
			c.fillStyle = '#B52224';
			c.beginPath();
			c.arc( rand + 10, y + 24, 10, 0, 7 );
			c.fill();
			c.fillStyle = '#FFFFFF';
			c.font = '600 34px ' + SCHRIFT;
			c.fillText( t.dach, rand + 34, y + 36 );
			y += 62;
		}
		c.font = '700 ' + groesse + 'px ' + SCHRIFT;
		zeilen.forEach( ( z ) => {
			y += hoch;
			c.fillText( z, rand, y - groesse * 0.22 );
		} );
		c.font = '400 34px ' + SCHRIFT;
		termin.forEach( ( z ) => {
			y += 46;
			c.fillText( z, rand, y );
		} );
		if ( t.nachweis ) {
			c.font = '400 24px ' + SCHRIFT;
			c.fillStyle = 'rgba(255,255,255,0.8)';
			c.fillText( umbrechen( c, t.nachweis, B - 2 * rand )[ 0 ], rand, y + 52 );
		}

		const lh = 62, lb = lh * logo.naturalWidth / logo.naturalHeight;
		c.drawImage( logo, rand, fuss + ( leiste - lh ) / 2, lb, lh );
		const sb = 190, sh = sb * 658 / 1000; // Tamil Dots in der Ecke
		c.drawImage( signet, B - sb, fuss + leiste - sh, sb, sh );
	}

	// Beitrag ohne Foto: Rubrik, Überschrift und Termin groß auf Tamil-Rot (ernste Meldungen auf Schwarz)
	function zeichnenText( flaeche, logo, signet ) {
		const c = flaeche.getContext( '2d' );
		const B = flaeche.width, H = flaeche.height, rand = 72;
		const story = flaeche.dataset.format === 'story';
		const oben = story ? 300 : 110, fuss = H - ( story ? 250 : 0 ) - 72;
		c.fillStyle = t.farbe;
		c.fillRect( 0, 0, B, H );
		c.fillStyle = '#FFFFFF';
		c.textBaseline = 'alphabetic';
		let y = oben;
		if ( t.dach ) {
			c.font = '600 38px ' + SCHRIFT;
			c.fillText( t.dach, rand, y );
			y += 34;
		}
		let groesse = 120, zeilen;
		do {
			groesse -= 4;
			c.font = '700 ' + groesse + 'px ' + SCHRIFT;
			zeilen = umbrechen( c, t.titel, B - 2 * rand );
		} while ( groesse > 48 && ( zeilen.length * groesse * 1.14 > ( fuss - y ) * 0.66 || zeilen.some( ( z ) => c.measureText( z ).width > B - 2 * rand ) ) );
		zeilen.forEach( ( z ) => {
			y += groesse * 1.14;
			c.fillText( z, rand, y - groesse * 0.14 );
		} );
		c.font = '400 40px ' + SCHRIFT;
		y += 24;
		umbrechen( c, t.zeile, B - 2 * rand ).slice( 0, 2 ).forEach( ( z ) => {
			y += 54;
			c.fillText( z, rand, y );
		} );
		c.drawImage( logo, rand, fuss - 84, 84 * logo.naturalWidth / logo.naturalHeight, 84 );
		const sb = 380, sh = sb * 658 / 1000; // Tamil Dots, rechts angeschnitten
		c.drawImage( signet, B - sb + 40, fuss - sh + ( story ? 0 : 120 ), sb, sh );
	}

	const schrift = ( name, url, mehr ) => new FontFace( name, 'url("' + url + '")', mehr ).load().then( ( f ) => document.fonts.add( f ) );
	Promise.all( [
		t.bild ? bild( t.bild ) : null, bild( t.logo ), bild( t.signet ),
		schrift( 'Tamil Bild', t.schrift, { weight: '100 900' } ),
		schrift( 'Tamil Bild Ta', t.tamil, { weight: '100 900', unicodeRange: 'U+0B80-0BFF' } ),
	] ).then( ( [ foto, logo, signet ] ) => {
		flaechen.forEach( ( f ) => {
			if ( foto ) {
				zeichnen( f, foto, logo, signet );
			} else {
				zeichnenText( f, logo, signet );
			}
			const knopf = document.querySelector( '[data-lade="' + f.dataset.format + '"]' );
			knopf.disabled = false;
			knopf.addEventListener( 'click', () => f.toBlob( ( blob ) => {
				const a = document.createElement( 'a' );
				a.href = URL.createObjectURL( blob );
				a.download = t.name + '-' + f.dataset.format + '.jpg';
				a.click();
				setTimeout( () => URL.revokeObjectURL( a.href ), 5000 );
			}, 'image/jpeg', 0.92 ) );
		} );
	} ).catch( () => {
		const p = document.createElement( 'p' );
		p.textContent = t.fehler;
		flaechen[ 0 ].closest( 'div' ).before( p );
	} );
} )();
