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
	const FELDER = [ 'standfirst', 'event_datum', 'event_ende', 'event_ort' ];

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

	wp.plugins.registerPlugin( 'tamil-pruefliste', {
		icon: null,
		render: function Pruefliste() {
			const liste = useListe();
			const { id, status } = useSelect( ( select ) => ( {
				id: select( 'core/editor' ).getCurrentPostId(),
				status: select( 'core/editor' ).getCurrentPostAttribute( 'status' ),
			} ), [] );
			const weiter = el( 'p', null, t.weiterText, ' ', el( 'a', { href: t.weiterUrl + id, target: '_blank', rel: 'noopener' }, t.weiterLink ) );
			return el( Fragment, null,
				el( PluginDocumentSettingPanel, { name: 'tamil-pruefliste', title: t.titel }, el( Liste, { liste } ), el( Schlagwoerter ) ),
				status === 'publish' || status === 'future' ? el( PluginDocumentSettingPanel, { name: 'tamil-weitersagen', title: t.weiter }, weiter ) : null,
				el( PluginPostPublishPanel, { title: t.weiter, initialOpen: true }, weiter ),
				el( PluginPrePublishPanel, { title: t.titel, initialOpen: true }, el( Liste, { liste } ) ) );
		},
	} );
} )();
