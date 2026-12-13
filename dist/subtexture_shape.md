# subtexture shape — generated 2026-12-13 from the kits: subtexture 0.8.0, git-lex 0.26.0, fm 0.1.0, md 0.2, git 0.3.0, git2 0.3.0, soul 0.16.2, copia 0.50.1, squad 0.2.1, pan 0.4.34, ravel 0.11.0, horae 0.1.1, punctum 0.2.0, canon 0.3, commonplace 0.3.0, autoknow 0.3.2
# Vocabulary IRIs: https://subtexture.org/ontology/<kit>/<Term>.  Instance IRIs: https://subtexture.org/<org>/<store>/<app>/<Class>/<id>.
# Frontmatter keys are <kit>.<Class>.<property> and bind to the Thing named by git-lex:id; undotted keys (title, tags) bind to the File node under fm:.
# Notation: Class < Super | ⌂ foldered (a markdown file under <Kit>/<Class>/) | prop! required | prop* multi-valued (declared) | prop→Class! exactly one link of that class required, prop→Class+ at least one, prop→Class? at most one | prop→Class object link | prop:type non-string | prop{a|b} enumerated

## subtexture 0.8.0
Thing  abstract author createdDate:dateTime cue description id→Thing relatedToId*→Thing title updatedDate:dateTime
Query < Thing  service! parameter sparql
Set < Thing  relatedToId→Query?
DefaultGraph < NamedGraph
NamedGraph < sd:NamedGraph  owner→Thing readableBy→Thing visibility{private|shared|public}
OntologyGraph < NamedGraph
VisibilityValue = {private | shared | public}

## git-lex 0.26.0
Thing < subtexture:Thing  id!→subtexture:Thing abstract author createdDate:dateTime cue description fileId→File kitManaged:boolean relatedToId*→subtexture:Thing title updatedDate:dateTime
Note < Thing ⌂
Query < Thing, subtexture:Query ⌂  service! parameter sparql
Skill < Thing ⌂  allowedTools argumentHint invocability{user|agent|both}
CurrentGraph < NamedGraph, subtexture:DefaultGraph
File
LexHistoryGraph < NamedGraph
NamedGraph < sd:NamedGraph, subtexture:NamedGraph  owner→subtexture:Thing readableBy→subtexture:Thing visibility{private|shared|public}
OntologyGraph < NamedGraph, subtexture:OntologyGraph
Repo < git2:Repository  agentEmail agentName created:date genesisSha kit optionalKit version
SpoEvent  assertedIn→git2:Commit retractedIn→git2:Commit
no domain: name
SkillInvocabilityValue = {user | agent | both}

## md 0.2
no domain: externalLink:anyURI internalLink linksTo mentions unresolvedLink

## git 0.3.0
Actor  actorName email
Annotation  commitId retracted:boolean
Blob  blamedAuthor blamedEmail blob language size:integer type
Branch < Reference
Changeset  changeType renamedTo
Commit  author→Actor authoredDate:dateTime changed→Changeset committedDate:dateTime committer→Actor hexsha message parent→Commit
File
Reference  commit→Commit shortName
Repo  genesisSha
Tag < Reference
no domain: blobHash path

## git2 0.3.0
BlameHunk  finalCommitId finalSignature→Signature finalStartLine:integer hunkPath linesInHunk:integer origCommitId origSignature→Signature origStartLine:integer
Blob  isBinary:boolean size:integer
Branch < Reference
Commit  author→Signature body committer→Signature file→IndexEntry message ordinalDerived:integer parent→Commit summary
DiffDelta  newPath oldPath status
IndexEntry  blob→Blob fileSize:integer mode:integer path
Reference  refName shorthand target→Commit
Repository
Signature  email offsetMinutes:integer seconds:integer signatureName xsdDateTimeDerived:dateTime
Tag < Reference
no domain: id

## soul 0.16.2
Exploration < git-lex:Thing ⌂  explorationId explorationStatus{exploring|active|paused|concluded} findings hypothesis
Foundation < git-lex:Thing  foundationId! signatory
Journal < git-lex:Thing ⌂  earthDate!:date soulDay!:integer emojimood journalId
Memory < git-lex:Thing ⌂  category{fact|preference|skill|observation|lesson|reference|decision} confidence{certain|likely|hypothesis|hunch} memoryId source
Note < git-lex:Note ⌂  noteId topic
Pursuit < git-lex:Thing ⌂  pursuitId
Query < git-lex:Query, git-lex:Thing ⌂
Skill < git-lex:Skill, git-lex:Thing ⌂
Soul < git-lex:Thing  soulId! alignment expertise role username visualSignature
no domain: relatedTo
CategoryValue = {fact | preference | skill | observation | lesson | reference | decision}
ConfidenceValue = {certain | likely | hypothesis | hunch}
ExplorationStatusValue = {exploring | active | paused | concluded}

## copia 0.50.1
Action < git-lex:Thing ⌂  actionDescription actionPrompt shortDescription suggestsPose→Pose  = {dancing | doing-yoga | lying | posing | sitting | standing | swimming | writing}
Being < Depictable, git-lex:Thing ⌂  beingId! beingDepictedBy beingDescription beingName sceneExpression sceneGaze scenePosture
Brief < git-lex:Thing ⌂
Dream < git-lex:Thing ⌂  dreamId! fromSoulDay!:integer dreamComposedAt:dateTime dreamConsumed:boolean dreamMomentId→Moment
FamiliarLookNote < git-lex:Thing ⌂  lookAnatomyReject:boolean lookBeingMatchScore{1..5} lookDescription lookEmotiveScore{1..5} lookFeelsLikeBeing:boolean lookStandout:boolean lookTechnicalScore{1..5} lookTechnicallySound:boolean lookTimestamp:dateTime  relatedToId→Image+
Item < Depictable, git-lex:Thing ⌂  itemId! affordance{wearable|holdable|prop} equippedByBeingId→Being inPlaceId→Place itemDepictedBy itemDescription itemName
Moment < git-lex:Thing  momentId! action→Action aestheticAppeal:decimal aestheticTechnical:decimal caption chevronString depictsId*→Depictable earthDay:date ernieImageAesScore:decimal familiar genLoras* genModel genSteps:integer gitBranch height:integer human inSetId*→Set origin{conversational|conversational-private|nocturne|dream|ui-request|direct-prompt|direct-chevron|direct-raw|composed-chevron|composed-prompt|claude-code-share|import} pixelSourceMomentId→Moment pose→Pose private:boolean promptFragment promptModel qwen35vl9bCaption qwenvl8bCaption renderPrompt renderRequest renderRequestDate:dateTime renderTimestamp:dateTime sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneNarrative sceneObjects* scenePosture sceneStyle seed sessionId sharedAt:dateTime sharedBy soulDay:integer sourceLines sourceMomentId*→Moment sourceUuids width:integer
Note < git-lex:Note, git-lex:Thing ⌂
Outfit < Depictable, git-lex:Thing ⌂  outfitId! includesItemId→Item outfitDepictedBy outfitDescription outfitName
Place < Depictable, git-lex:Thing ⌂  placeId! connectsToPlaceId→Place depictedBy firstVisited:date lastVisited:date placeDescription placeName sceneLighting sceneLocation sceneMood sceneObjects* sceneStyle
Pose < git-lex:Thing  shortDescription  = {arabesque | bent-over-desk | childs-pose | contrapposto | crossed-legs | diamond-legs | dive-streamline | down-dog | fetal | floating-supine | freestyle-reach | h-stance | hand-on-page | hip-pop | indian-style | leg-extension | open-body | over-the-shoulder | prone | s-curve | seated | split | spoon | straddle | supine | t-stance | treading | tree-pose | w-sit | warrior-2}
Query < git-lex:Query, git-lex:Thing ⌂
Scenario < git-lex:Thing ⌂  scenarioConcept!
ScenarioTake < git-lex:Thing ⌂  relatedToId→Place! relatedToId→Scenario! relatedToId→Being+ relatedToId→Brief+ relatedToId→Outfit+ relatedToId→Skill+
Set < git-lex:Thing, subtexture:Set ⌂  setId! setDescription
Shotlist < git-lex:Thing ⌂  shotlistMedium{image|video}  relatedToId→Brief!
Skill < git-lex:Skill, git-lex:Thing ⌂
Texture < git-lex:Thing ⌂  dateNoticed:date spark textureId textureKind
Depictable  renderRule
AffordanceValue = {wearable | holdable | prop}
LookScoreValue = {1..5}
MediumValue = {image | video}
OriginValue = {conversational | conversational-private | nocturne | dream | ui-request | direct-prompt | direct-chevron | direct-raw | composed-chevron | composed-prompt | claude-code-share | import}

## ravel 0.11.0
any Thing: relatedToId→subtexture:Thing
Entity < subtexture:Thing  entityId
Memory < subtexture:Thing  logEnd:integer logStart:integer memoryId memoryLevel:integer memoryModel memoryText windowEnd:dateTime windowStart:dateTime
RelationClaim < subtexture:Thing  polarity{assert|retract|question} supersedes→RelationClaim
Turn < subtexture:Thing  author claimedSender claimedSenderPane claimedSenderSession claimedSenderSoul claimedSenderUser modelSetting parentTurn→Turn role text timestamp:dateTime turnId
MemoryGraph < NamedGraph, subtexture:DefaultGraph
NamedGraph < subtexture:NamedGraph  owner→subtexture:Thing readableBy→subtexture:Thing visibility{private|shared|public}
ReaderGraph < NamedGraph  computedThrough→Turn readerBackend readerVersion
TranscriptGraph < NamedGraph, subtexture:DefaultGraph
no domain: atTurn→Turn detectionType detectorName exhibits mentions→Entity readerName textOrigin{authored|tool_result}
PolarityValue = {assert | retract | question}
TextOriginValue = {authored | tool_result}

## pan 0.4.34
Aesthetics < Node  aestheticScore!:decimal isUtility:boolean
AudioSet < MediaSet
Caption < Node
Depth < Node  depthMapPath! depthMax!:decimal depthMin!:decimal
Embedding < Node
Enrichment < Node  item→subtexture:Thing modelReplyPath modelRevision providerVersion
Face < Node  landmarks! headPose
Image < Media  aestheticsData→Enrichment depthData→Enrichment faceData→Enrichment imageAestheticCritique imageAestheticScore{0..100} imageAnatomyCritique imageAnatomyScore{0..100} imageSha256Hash imageTechnicalCritique imageTechnicalScore{0..100} labelData→Enrichment poseData→Enrichment regionData→RegionData sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneObjects scenePosture sceneStyle sceneSubjectOrientation textData→Enrichment
ImageSet < MediaSet
Instance < Node  fsRoot! instanceMode! listenPort!:integer localGraph primaryGraph sourceFormat
Label < Node
Media < Node  mediaPath! mediaType! sourceFile! captionData→Enrichment enrichmentCompleteDate:dateTime isPicked:boolean isRejected:boolean longCaption mediaCreatedDate:dateTime rating{0..5} renderPrompt renderRequestDate:dateTime renderRequestInformation shortCaption thumbnail→Thumbnail vectorData→Enrichment
MediaSet < Node, subtexture:Set  relatedToId→Query?
Node < subtexture:Thing  id!→subtexture:Thing bbox createdDate:dateTime description descriptor dim:integer enrichmentModel height:integer modelPromptPath path precision producedDate:dateTime provider relatedToId*→subtexture:Thing score:decimal text title updatedDate:dateTime vectorPath width:integer
Pose < Node  keypoints! overlayPath
Query < Node, subtexture:Query  service! sparql! parameter
Region < Node  maskPath polygon
RegionData < Enrichment  count!:integer requestMinConfidence:decimal requestNouns requestPolygonVerts:integer
Store < Node  mediaRoot!
TextLine < Node
Thumbnail < Node
Video < Media  duration:decimal frameRate:decimal
VideoSet < MediaSet
NamedGraph < subtexture:DefaultGraph, subtexture:NamedGraph  owner→subtexture:Thing readableBy→subtexture:Thing visibility{private|shared|public}
RatingValue = {0..5}
ScoreValue = {0..100}

## horae 0.1.1
QueueItem < subtexture:Thing  createdDate!:dateTime id!→subtexture:Thing process!{image|clip|dream} status!{queued|running|completed|failed|cancelled} attempts:integer claimedBy claimedDate:dateTime description lastError origin{direct|conversational|chevron|import} payload priority:integer relatedToId→subtexture:Thing step{compose|render|deliver} title updatedDate:dateTime
NamedGraph < subtexture:DefaultGraph, subtexture:NamedGraph  owner→subtexture:Thing readableBy→subtexture:Thing visibility{private|shared|public}
OriginValue = {direct | conversational | chevron | import}
ProcessValue = {image | clip | dream}
StatusValue = {queued | running | completed | failed | cancelled}
StepValue = {compose | render | deliver}
