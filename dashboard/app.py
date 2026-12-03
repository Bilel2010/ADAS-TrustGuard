"""ADAS TrustGuard Control Center — local academic simulation dashboard."""
import streamlit as st
import plotly.express as px
from trustguard.system.service import ROOT, SimulationService
from trustguard.system.dashboard_view import (simulate, sample, display_value as fmt, residual,
    road_figure, series_figure, trace_table, compare_table, benchmark_names, benchmark_report,
    benchmark_table, export_run, frame)

st.set_page_config(page_title='ADAS TrustGuard | Control Center',layout='wide',page_icon='🚘')
st.title('ADAS TrustGuard  /  Control Center')
st.caption('LABORATOIRE AUTOMOBILE · J13 · Simulation logicielle isolée · Aucune connexion à un véhicule réel')
st.sidebar.header('Control Center')
page=st.sidebar.radio('Navigation',['Accueil','Simulation & rejeu','Perception & CAN','IA & Safety','Benchmark J12','Export'])
service=SimulationService()
labels={'A':'A — AEB nominal','B':'B — TrustGuard déterministe','C':'C — TrustGuard + IA consultative'}
if 'bundle' not in st.session_state: st.session_state.bundle=None
if 'run_number' not in st.session_state: st.session_state.run_number=0
with st.sidebar.form('simulation_request'):
    st.subheader('Configuration')
    scenario=st.selectbox('Scénario J07',service.catalog())
    modes=st.multiselect('Architectures',list(labels),default=['A','B','C'],format_func=labels.get)
    start=st.form_submit_button('Lancer la simulation',use_container_width=True)
if start:
    if not modes: st.sidebar.error('Sélectionnez au moins une architecture.')
    else:
        st.session_state.bundle=None
        try:
            with st.spinner('Calcul de la boucle fermée sur VirtualBus…'):
                st.session_state.bundle=simulate(scenario,modes,service)
            st.session_state.run_number+=1
            st.sidebar.success('Simulation terminée.')
        except Exception as exc:
            st.error(f'Simulation non publiée : {exc}')
bundle=st.session_state.bundle
if bundle:
    results=bundle['results']; scenario_run=next(iter(results.values())).scenario
    st.sidebar.caption(f'Dernier résultat : {scenario_run} · {bundle["backend"]}')
    mode=st.sidebar.selectbox('Architecture affichée',list(results),format_func=labels.get,key=f'mode_{st.session_state.run_number}')
    result=results[mode]
    idx=st.sidebar.slider('Échantillon de rejeu',0,len(result.telemetry)-1,0,key=f'cycle_{st.session_state.run_number}_{mode}')
    row=sample(result,idx)
    st.caption(f'Résultat : {scenario_run} | {labels[mode]} | t = {row["time_s"]:.3f} s | {bundle["backend"]}')
else:
    results={}

if page=='Accueil':
    st.subheader('Plateforme de validation ADAS')
    st.markdown('**J03–J10** : physique, perception, AEB, CAN, anomalies et superviseur. **J11** : service intégré. **J12** : benchmark scientifique. **J13** : visualisation et export.')
    cols=st.columns(3)
    cols[0].metric('Scénarios disponibles',len(service.catalog()))
    cols[1].metric('Architectures',3)
    cols[2].metric('Modèle J09 local','Présent' if service.model_path.is_file() else 'Absent')
    st.info('Lancez un scénario depuis la barre latérale, puis ouvrez Simulation & rejeu. Les pages affichent le dernier résultat calculé, pas les paramètres en attente.')
    st.warning('Prototype académique : aucun résultat ne constitue une certification. Le benchmark J12 a identifié des collisions introduites par TrustGuard. L’IA reste consultative.')
    if bundle: st.dataframe(compare_table(results),hide_index=True,use_container_width=True)
elif page=='Benchmark J12':
    st.subheader('Validation indépendante — résultats archivés')
    names=benchmark_names()
    if not names: st.info('Aucun rapport complet J12. Exécutez run_j12.py et sa vérification avant de revenir ici.')
    else:
        selected=st.selectbox('Rapport vérifié',names,index=names.index('J12_final') if 'J12_final' in names else 0)
        try: report=benchmark_report(selected)
        except Exception as exc: st.error(f'Rapport refusé : {exc}')
        else:
            s=report['summary']; st.caption(f'Backend enregistré : {s["backend"]} · {s["simulation_count"]} simulations · intégrité vérifiée (pas authenticité)')
            cohort=st.radio('Cohorte',['all','regression','fresh'],horizontal=True,format_func=lambda v:{'all':'Toutes','regression':'Historique','fresh':'Nouveaux cas'}[v])
            df=benchmark_table(report,cohort); pairs=s['paired'][cohort]
            cols=st.columns(3); cols[0].metric('Collisions évitées',pairs['avoided']); cols[1].metric('Collisions introduites',pairs['introduced']); cols[2].metric('Trajectoires B/C identiques',pairs['BC_identical'])
            st.plotly_chart(px.bar(df,x='Mode',y='collisions',color='Mode',text='collisions',title='Collisions par architecture',template='plotly_dark'),use_container_width=True)
            st.dataframe(df[['Mode','simulations','collisions','collision_rate','precision','recall','f1','fpr','median_alert_delay_ms','false_brake_proxy_cycles']],hide_index=True,use_container_width=True)
            st.caption('Taux exprimés entre 0 et 1. A : diagnostic fusion/CAN ; B/C : état non NORMAL. Ce ne sont pas les métriques du classifieur J09.')
            st.plotly_chart(px.bar(df,x='Mode',y=['recall','fpr'],barmode='group',title='Rappel et fausses alertes',template='plotly_dark'),use_container_width=True)
            p=report['paired']; p=p if cohort=='all' else p[p.cohort==cohort]
            st.subheader('Cas introduits : risques ouverts')
            st.dataframe(p[p.introduced==True],hide_index=True,use_container_width=True)
            st.subheader('Résultats détaillés')
            runs=report['runs']; st.dataframe(runs if cohort=='all' else runs[runs.cohort==cohort],hide_index=True,use_container_width=True)
            st.subheader('Preuves sélectionnées des exigences J02'); st.dataframe(report['requirements'],hide_index=True,use_container_width=True)
            st.caption('Preuves de tests logiciels, pas satisfaction complète des exigences.')
            st.download_button('Exporter les comparaisons du rapport',p.to_csv(index=False).encode('utf-8'),'J12_comparaisons.csv','text/csv')
elif not bundle:
    st.info('Lancez d’abord une simulation via la barre latérale.')
elif page=='Simulation & rejeu':
    cols=st.columns(4)
    cols[0].metric('Vitesse ego',fmt(row['ego_speed_kmh'],' km/h',1)); cols[1].metric('Écart physique',fmt(row['true_gap_m'],' m'))
    cols[2].metric('État TrustGuard',fmt(row['supervisor_state'])); cols[3].metric('Frein appliqué',fmt(row['applied_brake_pct'],' %',0))
    st.caption(f'État AEB : {fmt(row["aeb_state"])} · Source : {fmt(row["source"])}')
    if row['collision']: st.error('Contact physique détecté à cet échantillon.')
    if row['terminal']: st.info('Échantillon terminal : aucun calcul de perception ni commande à cet instant.')
    st.plotly_chart(road_figure(result,idx),use_container_width=True)
    st.caption('Schéma de l’écart pare-chocs ; longueur des véhicules illustrative. Rejeu animé des échantillons calculés. Le bouton Rejouer anime uniquement la figure ; le curseur latéral synchronise les autres panneaux. Pas de temps réel garanti.')
    st.plotly_chart(series_figure(results,['true_gap_m'],'Comparaison des distances physiques','m'),use_container_width=True)
    st.plotly_chart(series_figure({mode:result},['ego_speed_kmh','target_speed_kmh'],'Vitesses','km/h'),use_container_width=True)
    st.dataframe(compare_table(results),hide_index=True,use_container_width=True)
elif page=='Perception & CAN':
    c=st.columns(4)
    c[0].metric('Radar',fmt(row['radar_distance_m'],' m')); c[1].metric('Caméra',fmt(row['camera_distance_m'],' m')); c[2].metric('Résidu',fmt(residual(row),' m')); c[3].metric('Fusion',fmt(row['fusion_status']))
    st.plotly_chart(series_figure({mode:result},['radar_distance_m','camera_distance_m','true_gap_m'],'Perception et vérité terrain (évaluation uniquement)','m'),use_container_width=True)
    st.caption('Les valeurs absentes restent N/D. La télémétrie J11 expose le statut de fusion mais pas la distance fusionnée ; aucune valeur n’est reconstruite artificiellement.')
    st.subheader('CAN Monitor')
    msg=st.selectbox('Message',['Tous',*sorted({x['message'] for x in result.can_trace})])
    current=st.checkbox('Filtrer par timestamp embarqué du cycle sélectionné',value=False)
    if current and row['tick'] is None: st.info('Pas de cycle CAN terminal.')
    else:
        trace=trace_table(result,msg,row['tick'] if current else None)
        st.dataframe(trace,hide_index=True,use_container_width=True)
        st.caption(f'{len(trace)} trames affichées. Tick = horodatage dans le message, non instant de réception (retards possibles).')
    st.write('Événements réseau du cycle :',row['network_events'] or ('N/D' if row['terminal'] else 'Aucun'))
elif page=='IA & Safety':
    c=st.columns(4); c[0].metric('Score IA',fmt(row['ai_score'],digits=4)); c[1].metric('Seuil J09',fmt(bundle['threshold'] if mode=='C' else None,digits=4)); c[2].metric('Source',fmt(row['source'])); c[3].metric('État',fmt(row['supervisor_state']))
    if mode=='C':
        fig=series_figure({mode:result},['ai_score'],'Isolation Forest — score consultatif','score')
        fig.add_hline(y=bundle['threshold'],line_dash='dash',annotation_text='Seuil J09'); st.plotly_chart(fig,use_container_width=True)
        st.write('Alerte IA brute :',fmt(row['ai_alert']))
    else: st.info('IA non active dans cette architecture.')
    st.plotly_chart(series_figure({mode:result},['authorized_brake_pct','applied_brake_pct'],'Autorisation et commande appliquée','%'),use_container_width=True)
    st.write('Motifs :',row['reasons'] or 'N/D'); st.caption('Labels d’exposition et vérité terrain : affichage après décision uniquement. L’IA n’autorise pas le freinage.')
    st.dataframe(frame(result)[['time_s','supervisor_state','source','ai_alert','exposure','reasons','network_events','authorized_brake_pct','applied_brake_pct']],hide_index=True,use_container_width=True)
elif page=='Export':
    st.subheader('Rapport de rejeu J13')
    st.dataframe(compare_table(results),hide_index=True,use_container_width=True)
    st.download_button('Télécharger le rapport ZIP',export_run(bundle),f'{scenario_run}_J13.zip','application/zip')
    st.caption('CSV par mode, synthèse JSON et empreintes SHA-256. Schéma J13 distinct des rapports J11/J12. Aucun fichier existant n’est écrasé.')
