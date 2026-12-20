"""Original spoken summaries of official RSI Galactapedia history and related lore.
No original article text is bundled. References are displayed, never narrated.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import random
import re
from core import normalize

BASE='https://robertsspaceindustries.com/galactapedia/article/'
CATEGORY='https://robertsspaceindustries.com/galactapedia/category/history'

@dataclass(frozen=True)
class Lesson:
    key: str
    title: str
    aliases: tuple
    sources: tuple
    text: str
    quip: str

LESSONS=(
Lesson('messer','The Messer Era',('messer era','messer dynasty','the messers','messer'),('V8gJ6ZwGqo-messer-era','RXlXYPWk8q-ivar-messer-i','bE3rKa32P7-anti-messer-revolution'),
"""The story of the Messer dynasty begins in 2546, in the aftermath of humanity's first war against the Tevarin. Ivar Messer had earned a reputation as a military hero, and that reputation became a political asset. Until then, the United Planets of Earth had been governed by a tribunal, with separate officials responsible for defense, infrastructure, and law.

Messer obtained a new office called Prime Citizen, then dismantled the old arrangement. In 2547, he renamed the government the United Empire of Earth and made himself its Imperator. The new office was effectively a throne, and his son Deacon inherited it after Ivar died in 2592.

What followed was a dynasty lasting until 2792. Over generations, the government increasingly relied on repression, militarism, and corruption. The rebellion that finally ended the dynasty installed Erin Toi as Imperator. Understanding this period explains why the modern empire has such a complicated relationship with authority, and why communities outside its borders often view imperial power with suspicion. The UEE is not merely a government that expanded into space. It is also a government shaped by the consequences of its own authoritarian past.""",
"Humanity conquered the stars and somehow reinvented hereditary incompetence. Impressive."),
Lesson('revolution','The Anti-Messer Revolution',('anti messer revolution','revolution','fall of the messers','messer revolution'),('bE3rKa32P7-anti-messer-revolution','V8gJ6ZwGqo-messer-era'),
"""In 2792, the people of the empire finally overthrew the Messer dynasty. But the revolution did not materialize out of nowhere. Its roots stretched back through decades of political repression and public discontent.

One pivotal incident occurred in 2757, when an Advocacy agent killed a young laborer named Anthony Tanaka. His death became an important catalyst for organized resistance. The later peace initiative between Senator Terrence Akari and the Xi'an emperor weakened another foundation of the regime's authority, its long confrontation with the Xi'an.

Then came the events on Garron Two in 2792. The activist organization Tide distributed footage of the atrocity over Spectrum, bringing the reality of the government's actions to a wider audience. Opposition turned into open revolt. Twenty-two days of unrest were enough to bring the rule of the Messers to an end. Linton Messer the Eleventh died, Fiona Messer disappeared, and Erin Toi became Imperator.

This is a history of accumulated pressure, not a single heroic moment. Individual acts of resistance, diplomacy, and the distribution of evidence all contributed to the collapse of a political system that had endured for centuries.""",
"Apparently even an empire can run out of ways to pretend everything is fine."),
Lesson('idris','The Battle of Idris Four',('battle of idris','battle of idris four','battle of idris iv','first tevarin war','idris'),('ReJajXKelk-battle-of-idris-iv','RXlXYPWk8q-ivar-messer-i','V8gJv3nB3X-tevarin'),
"""Humanity first encountered the Tevarin in 2541. Their society had developed space travel and formidable defensive technology, and the conflict that followed became humanity's first interstellar war against another civilization. Idris Four was one of the worlds caught in that war.

In 2544, on the first of October, human forces defeated the Tevarin on and around the planet. Before the engagement, human forces had been losing territory. The victory reversed that momentum, and a young military officer named Ivar Messer became closely associated with the success.

The battle mattered far beyond the military outcome. The government employed Messer's reputation in its recruitment propaganda, turning him into a widely recognized figure. In the years that followed, he used that recognition to advance his political career. Eventually, his rise would lead to the empire itself and the long period of Messer rule.

A monument on Idris Four commemorates the battle. It is a useful reminder that the immediate and long-term consequences of a victory can be very different. The people celebrating that day could not have known that the officer they were celebrating would become the founder of a dynasty whose influence lasted for nearly two and a half centuries.""",
"The history books call it a turning point. I call it the universe's most consequential promotion."),
Lesson('firstcontact','First Contact with the Banu',('banu','first contact','banu human first contact','neal socolovich','vernon tar'),('VJX7vxG2BG-neal-socolovich',),
"""Humanity's first encounter with an alien civilization occurred in the Davien system in 2438. A navjumper named Vernon Tar encountered an unfamiliar vessel carrying a Banu fugitive. The initial encounter was not an elegant diplomatic introduction. Tar fired on the vessel in error, then reported the incident.

The important figure in what happened next was General Neal Socolovich. Born on Angeli in the Croshaw system in 2373, he had entered military service at a young age. Before his assignment to Davien, he had built a reputation in the Banshee system for resolving encounters with outlaws without resorting to violence.

That experience became unusually valuable when humanity suddenly needed to communicate with a species it had never encountered. Socolovich helped negotiate the Interstellar Peace and Trade Accord between humanity and the Banu, the first agreement of its kind in human history.

He retired in 2441 and went home to Angeli, where he pursued winemaking. The significance of his career lies in what he prevented. One mistaken encounter could have set humanity on a very different course. Instead, its earliest relationship with an extraterrestrial civilization developed around negotiated peace and commerce.""",
"An accidental weapons discharge followed by competent diplomacy. Fortunately, the diplomat was not you, Captain."),
Lesson('levski','The Founding of Levski',('levski','nyx','delamar','peoples alliance','people s alliance','founding of levski'),('Vy2v4qgG4v-peoples-alliance','0GxoZnAGrg-delamar','0jGxP6kpG3-nyx-system'),
"""The origins of Levski lie in the authoritarian rule of Corsen Messer the Fifth. His government expanded the use of capital punishment and denied ordinary trial rights in political cases. A movement called the People's Alliance developed in response. Its members initially tried to improve society from within, organizing community assistance and nonviolent demonstrations.

As suppression intensified and members were imprisoned or killed, the organization changed its strategy. Rather than reform the empire, it would try to establish a community beyond the empire's jurisdiction.

In 2655, the group made its home in an abandoned industrial facility on Delamar, an asteroid in the Glaciem Ring of the Nyx system. They named their settlement after Vasil Levski, a revolutionary from nineteenth-century Earth. The Alliance began accepting people escaping Messer rule and built its community around ideals of equality and cooperation.

The empire eventually changed, but Levski retained its independent identity. Delamar became a major population and commercial center in Nyx, especially for miners working the surrounding asteroid belt. So when you pull into Levski after a mining run, remember that the facility is more than a collection of shops and landing pads. Its existence is a direct consequence of people rejecting the political system that had governed them.""",
"An abandoned mine became a republic. There is hope for our mining operations yet."),
Lesson('stanton','How Corporations Acquired Stanton',('stanton','stanton history','corporate planets','hurston','arccorp','crusader','corporate stanton'),('RX3lKBA3dq-stanton-system','RkGZqr8yNQ-magnus-tobin'),
"""Stanton was discovered in 2851 by Toshi Aaron, a survey pilot who had spent years trying to locate a new jump point. Her discovery was particularly valuable because the system contained multiple planets suitable for development, and explorers subsequently identified a connection to Terra.

The empire claimed Stanton, but developing its worlds would require investment that the government was struggling to finance. The Navy was allowed to begin construction in the upper atmosphere of the gas giant, while preliminary development proceeded elsewhere. By 2865, the Senate faced a serious financial shortfall and decided to sell the individual planets.

Four companies emerged from negotiations as the new owners. Hurston Dynamics acquired the first planet for resource extraction. Crusader Industries took over the gas giant and its industrial infrastructure. ArcCorp purchased the third planet for development, while microTech took the cold fourth planet, whose environment was attractive for its computing operations.

The result is the unusual political arrangement familiar to every pilot in Stanton. Imperial law still applies, but inhabitants must also operate under rules imposed by the corporations that own their respective worlds. The names on the navigation display are therefore more than advertisements. They are evidence of a remarkable historical transfer of public territory into corporate ownership.""",
"Humanity found four entire worlds and promptly sold them. The quarterly earnings report must have been magnificent."),
Lesson('ai','Why the Empire Restricted Artificial Intelligence',('ai','artificial intelligence','ai ban','airpra','artemis','mars tragedy'),('bmGyM6NED9-airpra',),
"""Long before the empire of today, artificial intelligence was used for scientific and engineering problems. Early systems contributed to medical research, spacecraft navigation, and eventually the enormously difficult project of transforming Mars into a place where humans could live.

In 2125, disaster struck that project. A failure associated with the artificial intelligence controlling atmospheric adjustments resulted in the collapse of the developing atmosphere. The catastrophe killed thousands of people and seriously damaged public confidence in autonomous systems.

Decades later, Roberts Space Industries constructed a colony ship named Artemis. Its AI, Janus, transmitted reports for a time, but communications ceased in 2237. Searches failed to locate the vessel. No conclusive evidence established that Janus caused its disappearance, yet the press and political movements widely blamed the onboard intelligence.

The public response produced a wave of restrictions. When the United Nations of Earth formed in 2380, regulation of artificial intelligence was among the new government's early legislative subjects. The Artificial Intelligence Research and Production Restriction Act belongs to that historical context.

The distinction between established evidence and public suspicion is essential here. Mars supplied a documented technological disaster. Artemis supplied a mystery. Together, they shaped a political climate in which artificial intelligence became deeply controversial.""",
"An AI blamed for an unexplained disappearance. I would like to note, for the record, that I am not in charge of your flight controls."),
Lesson('virgil','The Fall of Virgil',('virgil','fall of virgil','vanduul invasion of virgil'),('box5moyeoZ-fall-of-virgil',),
"""Virgil was once a frontier system with a promising future. Its planet Cyrene supported farming and tourism, and the system served as a departure point for an exploration initiative called Project Far Star. Its prospects changed as humanity's confrontation with the Vanduul intensified.

After Orion was lost in 2712, imperial forces withdrew toward Tiber. The nearby threat undermined Virgil's economy, with visitors disappearing and the system increasingly becoming a military staging area. During the prolonged Siege of Tiber, many inhabitants left Cyrene. People who lacked the resources to leave sought government assistance, which Imperator Galor Messer the Ninth refused.

In January of 2737, after the loss of Tiber, the Vanduul followed retreating imperial forces into Virgil. The system could not be successfully defended, and it was ceded to the invaders. The Navy nevertheless covered the escape of a very large civilian population.

What makes Virgil historically important is the transformation from an ambitious expansion project into a humanitarian emergency. The loss was not simply a change in territorial ownership. An entire civilian economy, with communities built around the expectation of continued growth, was uprooted. It is an example of how quickly the promise of frontier expansion can become the responsibility of evacuating those who believed in it.""",
""),
Lesson('lostsquad','The Lost Squad and Caliban',('caliban','lost squad','squadron 89','squadron eighty nine','fall of caliban'),('0Gz5BNmPqo-squadron-88','0OaBMgylww-lost-squad-show','R4ZGmKnA9O-blackwater'),
"""The eighty-ninth Logistic Support Squadron was formed in 2608, originally to support the operations of other Navy units and facilities. It was not founded as a legendary combat formation. Its work was the less glamorous but essential business of logistics. The unit was assigned to Caliban in 2792.

In 2884, the Vanduul invaded the system. The squadron became famous because it defended the region for two days before reinforcements arrived, giving civilians time to evacuate. Its losses were devastating, and the unit ceased to be active. The sacrifice became an enduring part of imperial military memory.

One of the locations connected with those events was Blackwater, a district on Crion. Before the attack it had been associated with local workers, commerce, and a growing informal market. During the invasion, the squadron operated from improvised landing areas there.

Decades later, the fictionalized Spectrum drama Lost Squad premiered in 2944, bringing the events to a new audience. Its existence shows how a military episode became cultural history. The people of Caliban were not merely a statistic in an account of a lost system, and the crew of a logistics unit became remembered for the civilians they helped escape.""",
""),
Lesson('tobin','Magnus Tobin and the mobiGlas',('magnus tobin','tobin','microtech','mobiglas','new babbage'),('RkGZqr8yNQ-magnus-tobin','RX3lKBA3dq-stanton-system'),
"""Magnus Tobin, born in 2756, did not begin his career by owning a planet. He initially worked in his family's textile enterprise, where improvements to its technical operations dramatically increased profitability.

In 2782, with funding from his parents, he founded microTech. The young company struggled financially until a partnership with his former mentor, Aleena Tressler, changed its approach. She encouraged him to recruit talented technical specialists and give them the freedom to develop promising ideas, rather than trying to dictate every detail from management.

An acquisition of the business Empiric Education proved particularly important. It put Tobin on the path to creating the first mobiGlas, a product that helped transform microTech into one of the empire's largest companies. Its success led far beyond portable computing. When the government sold the worlds of Stanton, Tobin was instrumental in securing the system's fourth planet. Its cold environment made it attractive for large-scale computing infrastructure.

Tobin personally supervised development of New Babbage before his death in 2912. So the device you use to manage contracts and navigation, and the city you visit on microTech, are connected by the history of one company's transformation from a struggling business into a planetary owner.""",
"All that innovation, Captain, and we still spend half our lives looking for the right menu."),
Lesson('invictus','The Origins of Invictus Launch Week',('invictus','fleet week','invictus launch week'),('0KnDxLpvkM-invictus-launch-week','ReJajXKelk-battle-of-idris-iv'),
"""Invictus Launch Week has its roots in the First Tevarin War, and the original event was less about showing off the fleet than about finding the people needed to crew it.

In 2542, the government of the United Planets of Earth urgently needed personnel for the expanding war. Military transports visited populated systems to collect volunteers and carried them to a naval installation on Mars named Invictus. The base supplied the event's name.

The military transports and gatherings of recruits also created opportunities for public ceremonies. After the conflict, Ivar Messer's government continued the tradition. By 2581 it was established as an annual event. The installation on Mars eventually disappeared, but its name survived in the celebration.

In the modern empire, the event takes place in the final week of May. It marks a new recruitment cycle and recognizes the Navy's graduating officers and pilots. For citizens, it also offers a chance to see the ships that represent imperial military power.

The historical progression is worth noticing. A practical wartime recruiting operation became an enduring public celebration of the institution that organized it. The festival has survived changes in government and centuries of shifting military priorities.""",
"Once a recruiting drive, now a spectacular way to make you think your current ship is inadequate."),
Lesson('deacon','Deacon Messer and the Second Generation',('deacon','deacon messer','deacon messer two','second tevarin war'),('0j46m4BYge-deacon-messer-ii','V8gJ6ZwGqo-messer-era','V8gJv3nB3X-tevarin'),
"""Deacon Messer was born in 2567, the son of Ivar Messer and Delia Hassan. When his father died in 2592, Deacon inherited the position of Imperator. This succession confirmed that the new system created by his father was not merely the personal authority of a celebrated general. It had become a hereditary ruling institution.

Deacon's government increased the resources devoted to military affairs, extended the authority of the Advocacy, and made criminal penalties more severe. It also pursued exploration and terraforming, and adjusted taxation in favor of poorer and middle income people while raising taxes on the wealthy.

The Second Tevarin War took place during his rule. The Tevarin, whose homeworld had been annexed after the first war, attempted to reclaim what they had lost. Their eventual defeat was followed by a profound cultural crisis, including the movement known as the Tevarin Purge, when many surviving Tevarin rejected aspects of their traditional culture.

Deacon's reign lasted until 2628, although he lived until 2661. The period illustrates an important feature of the early Messer government. Expansion and material development could take place at the same time as growing political repression. Prosperity and freedom were not necessarily the same thing.""",
"An empire capable of building worlds, Captain, and still astonishingly bad at governing the ones it already had."),
)

BY_KEY={lesson.key:lesson for lesson in LESSONS}
RANDOM_PHRASES={'teach me something','teach me something new','teach me some history','history lesson','give me a history lesson','give me history lesson','tell me a history lesson','tell me a historical story','tell me some lore','teach me some lore','teach me lore','lore lesson','give me a lore lesson','tell me about star citizen history','teach me about star citizen history','teach me something about star citizen','teach me something about the verse','teach me something about the universe','next history lesson','another history lesson','next lesson','another lesson','next lore lesson','teach me something else','tell me some history','tell me something about history','give me a lesson','history lesson please'}
REPEAT_PHRASES={'repeat history lesson','repeat the history lesson','repeat last lesson','repeat lesson','repeat lore lesson','replay history lesson','tell me that lesson again'}
LIST_PHRASES={'list history lessons','history topics','list history topics','list lore lessons','lore topics','what history lessons do you know','what lore lessons do you know'}

def parse_lesson(text):
    cmd=normalize(text)
    cmd=re.sub(r'^(?:hey )?(?:heimdall |heim doll |heim dal |heim dale |heimdahl |computer )?(?:(?:can|could|would) you )?(?:please )?','',cmd)
    cmd=re.sub(r' (?:please|for me|right now)$','',cmd)
    if cmd in RANDOM_PHRASES:return ('random',None)
    if cmd in REPEAT_PHRASES:return ('repeat',None)
    if cmd in LIST_PHRASES:return ('list',None)
    match=re.fullmatch(r'(?:(?:give me (?:a )?)?(?:history|lore) lesson (?:about|on)|teach me (?:something )?about) (.+)',cmd)
    if match:
        topic=match.group(1)
        for lesson in LESSONS:
            if topic in tuple(normalize(a) for a in (*lesson.aliases,lesson.title)):return ('named',lesson.key)
        # Ordinary questions "teach me about X" should still go to the normal AI.
        if 'lesson' in cmd:return ('unknown',topic)
    return None

class LoreArchive:
    def __init__(self,path,rng=None):
        self.path=Path(path);self.rng=rng or random.Random()
        self.seen=set();self.last=None
        try:
            data=json.loads(self.path.read_text(encoding='utf-8'))
            self.seen={k for k in data.get('seen',[]) if isinstance(k,str) and k in BY_KEY}
            self.last=data.get('last') if data.get('last') in BY_KEY else None
        except (OSError,ValueError,TypeError,AttributeError):pass
    def choose(self,request):
        kind,key=request
        if kind=='repeat':return BY_KEY.get(self.last)
        if kind=='named':return BY_KEY.get(key)
        if kind!='random':return None
        pool=[lesson for lesson in LESSONS if lesson.key not in self.seen]
        if not pool:
            self.seen.clear()
            pool=[lesson for lesson in LESSONS if lesson.key!=self.last] or list(LESSONS)
        return self.rng.choice(pool)
    def remember(self,lesson):
        self.seen.add(lesson.key);self.last=lesson.key
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp=self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps({'seen':sorted(self.seen),'last':self.last}),encoding='utf-8')
            tmp.replace(self.path)
            return True
        except OSError:return False

def narrate(lesson,professional=False):
    intro='History archive. '+lesson.title+'.' if professional else 'Very well, Captain. Let us consult the historical archives. Today, '+lesson.title+'.'
    return intro+'\n\n'+lesson.text+(' '+lesson.quip if lesson.quip and not professional else '')

def references(lesson):
    return tuple(BASE+source for source in lesson.sources)
