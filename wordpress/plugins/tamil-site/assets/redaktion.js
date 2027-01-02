/**
 * Prüfliste im Block-Editor: Kasten in der Seitenleiste und vor dem Veröffentlichen. Die Regeln stehen in
 * includes/redaktion.php; hier wird nur der ungespeicherte Stand hingeschickt und die Antwort gezeigt.
 */
( function () {
	'use strict';
	const { createElement: el, useEffect, useState, Fragment } = wp.element;
	const { useSelect } = wp.data;
	const { PluginDocumentSettingPanel, PluginPrePublishPanel, PluginPostPublishPanel } = wp.editor;
	const t = window.tamilSiteRedaktion;
	const FELDER = [ 'standfirst', 'event_datum', 'event_ende', 'event_ort', 'ticket_url' ];

	// Die Felder „Vorspann und Termin“ sind ein klassischer Kasten außerhalb des Editor-Speichers.
	function felderLesen() {
		const felder = {};
		FELDER.forEach( ( name ) => {
			const feld = document.getElementById( 'tamil-site-' + name );
			if ( feld ) {
				felder[ name ] = feld.value;
			}
		} );
		return felder;
	}

	// Strg+S: Der Editor speichert nur, wenn sich im Text etwas geändert hat; Änderungen allein im Kasten gingen verloren.
	let kasten = false;
	document.addEventListener( 'input', ( e ) => {
		kasten = kasten || !! ( e.target.closest && e.target.closest( '.postbox [id^="tamil-"]' ) );
	} );
	document.addEventListener( 'keydown', ( e ) => {
		if ( kasten && ( e.ctrlKey || e.metaKey ) && ! e.shiftKey && ! e.altKey && e.key.toLowerCase() === 's' ) {
			kasten = false;
			e.preventDefault();
			const editor = wp.data.select( 'core/editor' );
			if ( ! editor.isEditedPostDirty() && editor.isEditedPostSaveable() ) {
				wp.data.dispatch( 'core/editor' ).savePost();
			}
		}
	}, true );

	function useFelder() {
		const [ felder, setzen ] = useState( felderLesen );
		useEffect( () => {
			const neu = ( e ) => {
				if ( e.target && e.target.id && e.target.id.startsWith( 'tamil-site-' ) ) {
					setzen( felderLesen() );
				}
			};
			document.addEventListener( 'change', neu );
			const spaeter = setTimeout( () => setzen( felderLesen() ), 1500 ); // der Kasten kommt nach dem Editor
			return () => {
				document.removeEventListener( 'change', neu );
				clearTimeout( spaeter );
			};
		}, [] );
		return felder;
	}

	function useListe() {
		const felder = useFelder();
		const stand = useSelect( ( select ) => {
			const e = select( 'core/editor' );
			return JSON.stringify( {
				id: e.getCurrentPostId(),
				titel: e.getEditedPostAttribute( 'title' ) || '',
				inhalt: e.getEditedPostContent() || '',
				kategorien: e.getEditedPostAttribute( 'categories' ) || [],
				schlagwoerter: ( e.getEditedPostAttribute( 'tags' ) || [] ).length,
				bild: e.getEditedPostAttribute( 'featured_media' ) || 0,
				auszug: e.getEditedPostAttribute( 'excerpt' ) || '',
			} );
		}, [] );
		const [ liste, setzen ] = useState( null );
		const schluessel = stand + JSON.stringify( felder );
		useEffect( () => {
			let aktuell = true;
			const warten = setTimeout( () => {
				const { id, auszug, ...daten } = JSON.parse( stand );
				if ( ! id ) {
					return;
				}
				const f = Object.assign( {}, felder );
				if ( ! ( f.standfirst || '' ).trim() ) {
					f.standfirst = auszug;
				}
				wp.apiFetch( { path: '/tamil-site/v1/pruefung/' + id, method: 'POST', data: Object.assign( daten, { felder: f } ) } )
					.then( ( r ) => aktuell && setzen( r ) )
					.catch( () => {} ); // ohne Antwort bleibt die letzte Liste stehen
			}, 900 );
			return () => {
				aktuell = false;
				clearTimeout( warten );
			};
		}, [ schluessel ] );
		return liste;
	}

	// Der Kasten unten ist bei neuen Nutzern zugeklappt; darum steht der Vorspann auch in der Seitenleiste. Geschrieben wird
	// in das Feld des Kastens, gespeichert also an einer Stelle.
	function Vorspann() {
		const felder = useFelder();
		const text = felder.standfirst || '';
		const schreiben = ( neu ) => {
			const feld = document.getElementById( 'tamil-site-standfirst' );
			if ( feld ) {
				feld.value = neu;
				[ 'input', 'change' ].forEach( ( art ) => feld.dispatchEvent( new Event( art, { bubbles: true } ) ) );
			}
		};
		return 'standfirst' in felder
			? el( PluginDocumentSettingPanel, { name: 'tamil-vorspann', title: t.vorspann },
				el( wp.components.TextareaControl, { __nextHasNoMarginBottom: true, label: t.vorspann, hideLabelFromVision: true, rows: 4, value: text, onChange: schreiben, help: t.vorspannHilfe.replace( '%d', text.trim().length ) } ) )
			: null;
	}

	// Im Text erkannter Termin: füllt Beginn und Ende im Kasten „Vorspann und Termin“, gespeichert wird mit dem Beitrag
	function Termin( { termin } ) {
		return el( 'div', { style: { margin: '6px 0' } }, el( wp.components.Button, {
			variant: 'secondary',
			size: 'small',
			onClick: () => [ 'event_datum', 'event_ende' ].forEach( ( name ) => {
				const feld = document.getElementById( 'tamil-site-' + name );
				if ( feld && termin[ name ] ) {
					feld.value = termin[ name ];
					[ 'input', 'change' ].forEach( ( art ) => feld.dispatchEvent( new Event( art, { bubbles: true } ) ) );
				}
			} ),
		}, termin.text ) );
	}

	function Gruppe( { titel, punkte, rot } ) {
		return punkte.length
			? el( Fragment, null,
				el( 'p', { style: { fontWeight: 600, margin: '8px 0 4px', color: rot ? '#b32d2e' : undefined } }, titel ),
				el( 'ul', { style: { margin: '0 0 8px 18px', listStyle: 'disc' } }, punkte.map( ( p ) => el( 'li', { key: p.kurz + p.text }, p.text, p.termin ? el( Termin, { termin: p.termin } ) : null ) ) ) )
			: null;
	}

	function Liste( { liste } ) {
		if ( ! liste ) {
			return el( 'p', null, t.laeuft );
		}
		if ( ! liste.length ) {
			return el( 'p', null, t.gut );
		}
		return el( 'div', { className: 'tamil-pruefliste', 'aria-live': 'polite' },
			el( Gruppe, { titel: t.fehlt, rot: true, punkte: liste.filter( ( p ) => p.art === 'fehlt' ) } ),
			el( Gruppe, { titel: t.tipp, punkte: liste.filter( ( p ) => p.art !== 'fehlt' ) } ) );
	}

	// Vorhandene Schlagwörter, die im Beitrag vorkommen (includes/schlagwoerter.php)
	function Schlagwoerter() {
		const { id, titel, inhalt, tags } = useSelect( ( select ) => {
			const e = select( 'core/editor' );
			return {
				id: e.getCurrentPostId(),
				titel: e.getEditedPostAttribute( 'title' ) || '',
				inhalt: e.getEditedPostContent() || '',
				tags: e.getEditedPostAttribute( 'tags' ),
			};
		}, [] );
		const [ liste, setzen ] = useState( [] );
		const schluessel = JSON.stringify( [ id, titel, inhalt, tags ] );
		useEffect( () => {
			let aktuell = true;
			const warten = setTimeout( () => {
				if ( id && Array.isArray( tags ) ) {
					wp.apiFetch( { path: '/tamil-site/v1/schlagwoerter/' + id, method: 'POST', data: { titel, inhalt, tags } } )
						.then( ( r ) => aktuell && setzen( r ) )
						.catch( () => {} );
				}
			}, 1200 );
			return () => {
				aktuell = false;
				clearTimeout( warten );
			};
		}, [ schluessel ] );
		const offen = liste.filter( ( v ) => ! ( tags || [] ).includes( v.id ) );
		return offen.length
			? el( 'div', { className: 'tamil-schlagwoerter' },
				el( 'p', { style: { margin: '8px 0 4px' } }, t.schlagwort ),
				el( 'div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px' } }, offen.map( ( v ) => el( wp.components.Button, {
					key: v.id,
					variant: 'secondary',
					size: 'small',
					onClick: () => wp.data.dispatch( 'core/editor' ).editPost( { tags: [ ...( tags || [] ), v.id ] } ),
				}, '+ ' + v.name ) ) ) )
			: null;
	}

	// Ältere Beiträge zum Thema (includes/verweise.php): ein Klick setzt „Mehr dazu: …“ hinter den passenden Absatz
	function Verweise() {
		const { id, titel, inhalt, tags } = useSelect( ( select ) => {
			const e = select( 'core/editor' );
			return {
				id: e.getCurrentPostId(),
				titel: e.getEditedPostAttribute( 'title' ) || '',
				inhalt: e.getEditedPostContent() || '',
				tags: e.getEditedPostAttribute( 'tags' ) || [],
			};
		}, [] );
		const [ liste, setzen ] = useState( [] );
		const schluessel = JSON.stringify( [ id, titel, inhalt, tags ] );
		useEffect( () => {
			let aktuell = true;
			const warten = setTimeout( () => {
				if ( id && inhalt ) {
					wp.apiFetch( { path: '/tamil-site/v1/verweise/' + id, method: 'POST', data: { titel, inhalt, tags } } )
						.then( ( r ) => aktuell && setzen( r ) )
						.catch( () => {} );
				}
			}, 1500 );
			return () => {
				aktuell = false;
				clearTimeout( warten );
			};
		}, [ schluessel ] );
		const einsetzen = ( v ) => {
			const lesen = wp.data.select( 'core/block-editor' );
			const bloecke = lesen.getBlocks();
			const glatt = ( b ) => wp.blocks.getBlockContent( b ).toLowerCase().replace( /ß/g, 'ss' ).normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /([aou])e/g, '$1' );
			let stelle = bloecke.findIndex( ( b ) => b.name === 'core/paragraph' && glatt( b ).includes( v.wort ) );
			stelle = stelle < 0 ? bloecke.length - 1 : stelle;
			const a = document.createElement( 'a' );
			a.href = v.url;
			a.textContent = v.titel;
			const block = wp.blocks.createBlock( 'core/paragraph', { content: t.verweisVor + ' ' + a.outerHTML } );
			wp.data.dispatch( 'core/block-editor' ).insertBlock( block, stelle + 1 ); // wählt den neuen Absatz aus, der Editor rollt hin
		};
		return liste.length
			? el( 'div', { className: 'tamil-verweise' },
				el( 'p', { style: { margin: '12px 0 4px' } }, t.verweis ),
				el( 'ul', { style: { margin: 0 } }, liste.map( ( v ) => el( 'li', { key: v.id, style: { margin: '0 0 8px' } },
					el( 'a', { href: v.url, target: '_blank', rel: 'noopener' }, v.titel ), ' (' + v.datum + ') ',
					el( wp.components.Button, { variant: 'secondary', size: 'small', onClick: () => einsetzen( v ), 'aria-label': t.verweisSetzen + ': ' + v.titel }, t.verweisSetzen ) ) ) ) )
			: null;
	}

	// Bildausschnitt: der Punkt, der in jeder Karte zu sehen bleibt (includes/bildausschnitt.php). Gespeichert wird gleich
	// am Bild, nicht erst mit dem Beitrag: Er gilt überall, wo dieses Bild steht.
	function Ausschnitt() {
		const bild = useSelect( ( select ) => {
			const id = select( 'core/editor' ).getEditedPostAttribute( 'featured_media' );
			return id ? select( 'core' ).getMedia( id, { context: 'edit' } ) : null;
		}, [] );
		const [ punkt, setzen ] = useState( null );
		const [ stand, melden ] = useState( '' );
		const id = bild ? bild.id : 0;
		useEffect( () => {
			const teile = ( ( bild && bild.meta && bild.meta.tamil_fokus ) || '' ).split( ' ' );
			setzen( teile.length === 2 ? { x: teile[ 0 ] / 100, y: teile[ 1 ] / 100 } : null );
			melden( '' );
		}, [ id ] );
		if ( ! bild || bild.media_type !== 'image' ) {
			return null;
		}
		const groessen = ( bild.media_details && bild.media_details.sizes ) || {};
		const url = ( groessen.medium_large || groessen.large || {} ).source_url || bild.source_url;
		const speichern = ( neu ) => {
			setzen( neu );
			melden( t.laeuftFokus );
			wp.apiFetch( { path: '/wp/v2/media/' + id, method: 'POST', data: { meta: { tamil_fokus: neu ? Math.round( neu.x * 100 ) + ' ' + Math.round( neu.y * 100 ) : '' } } } )
				.then( () => melden( t.fokusDa ), () => melden( t.fokusNicht ) );
		};
		const lage = punkt || { x: 0.5, y: 0.3 };
		const vorschau = ( breite, verhaeltnis ) => el( 'img', { src: url, alt: '', style: { width: breite, aspectRatio: verhaeltnis, objectFit: 'cover', objectPosition: lage.x * 100 + '% ' + lage.y * 100 + '%', borderRadius: '4px' } } );
		return el( PluginDocumentSettingPanel, { name: 'tamil-ausschnitt', title: t.fokus },
			el( 'p', null, t.fokusText ),
			el( wp.components.FocalPointPicker, { __nextHasNoMarginBottom: true, url, value: lage, onDrag: setzen, onChange: speichern } ),
			el( 'p', { style: { margin: '12px 0 4px' } }, t.fokusVorschau ),
			el( 'div', { style: { display: 'flex', gap: '8px', alignItems: 'flex-start' } }, vorschau( '62%', '16 / 9' ), vorschau( '30%', '1 / 1' ) ),
			el( 'p', { 'aria-live': 'polite', style: { minHeight: '1.5em', margin: '8px 0' } }, stand ),
			punkt ? el( wp.components.Button, { variant: 'tertiary', size: 'small', onClick: () => speichern( null ) }, t.fokusWeg ) : null );
	}

	// Entwurf per Link zeigen (includes/vorschau-link.php)
	function Entwurf( { id } ) {
		const [ link, setzen ] = useState( null );
		const [ stand, melden ] = useState( '' );
		const rufen = ( method ) => wp.apiFetch( { path: '/tamil-site/v1/vorschau/' + id, method } ).then( ( r ) => {
			setzen( r );
			melden( '' );
		}, () => melden( t.entwurfNicht ) );
		useEffect( () => {
			wp.apiFetch( { path: '/tamil-site/v1/vorschau/' + id } ).then( setzen, () => {} );
		}, [ id ] );
		const kopieren = wp.compose.useCopyToClipboard( link ? link.url : '', () => melden( t.entwurfDa ) );
		const da = link && link.url;
		return el( PluginDocumentSettingPanel, { name: 'tamil-entwurf', title: t.entwurf },
			el( 'p', null, t.entwurfText ),
			da ? el( 'p', null, t.entwurfBis.replace( '%s', link.bis ) ) : null,
			el( 'div', { style: { display: 'flex', flexWrap: 'wrap', gap: '8px' } },
				da
					? el( Fragment, null,
						el( wp.components.Button, { variant: 'secondary', size: 'compact', ref: kopieren }, t.entwurfKopie ),
						el( wp.components.Button, { variant: 'tertiary', size: 'compact', isDestructive: true, onClick: () => rufen( 'DELETE' ) }, t.entwurfWeg ) )
					: el( wp.components.Button, { variant: 'secondary', size: 'compact', onClick: () => rufen( 'POST' ) }, t.entwurfNeu ) ),
			el( 'p', { 'aria-live': 'polite', style: { minHeight: '1.5em', margin: '8px 0 0' } }, stand ) );
	}

	wp.plugins.registerPlugin( 'tamil-pruefliste', {
		icon: null,
		render: function Pruefliste() {
			const liste = useListe();
			// Beim ersten Mal offen; was jemand zuklappt, bleibt zu
			useEffect( () => {
				wp.data.dispatch( 'core/preferences' ).setDefaults( 'core', { openPanels: [ 'post-status', 'tamil-pruefliste/tamil-vorspann', 'tamil-pruefliste/tamil-pruefliste' ] } );
				wp.data.dispatch( 'core/editor' ).removeEditorPanel( 'discussion-panel' ); // Kommentare gibt es nicht
			}, [] );
			const { id, status } = useSelect( ( select ) => ( {
				id: select( 'core/editor' ).getCurrentPostId(),
				status: select( 'core/editor' ).getCurrentPostAttribute( 'status' ),
			} ), [] );
			const weiter = el( 'p', null, t.weiterText, ' ', el( 'a', { href: t.weiterUrl + id, target: '_blank', rel: 'noopener' }, t.weiterLink ) );
			return el( Fragment, null,
				el( Vorspann ),
				el( PluginDocumentSettingPanel, { name: 'tamil-pruefliste', title: t.titel }, el( Liste, { liste } ), el( Schlagwoerter ), el( Verweise ) ),
				el( Ausschnitt ),
				[ 'draft', 'pending', 'future' ].includes( status ) ? el( Entwurf, { id } ) : null,
				status === 'publish' || status === 'future' ? el( PluginDocumentSettingPanel, { name: 'tamil-weitersagen', title: t.weiter }, weiter ) : null,
				el( PluginPostPublishPanel, { title: t.weiter, initialOpen: true }, weiter ),
				el( PluginPrePublishPanel, { title: t.titel, initialOpen: true }, el( Liste, { liste } ) ) );
		},
	} );
} )();
