# subtexture shape — generated 2026-09-17 from the kits: subtexture 0.1.0, git-lex 0.18.1, fm 0.1.0, md 0.2, git 0.3.0, git2 0.3.0, soul 0.13.0, copia 0.36.0, ravel 0.2.0, pan 0.4.6
# Vocabulary IRIs: https://repolex.ai/ontology/<kit>/<Term>.  Instance IRIs: https://repolex.ai/<app>/<Class>/<id>.
# Frontmatter keys are <kit>.<Class>.<property> and bind to the Thing named by git-lex:id; undotted keys (title, tags) bind to the File node under fm:.
# Notation: Class < Super | ⌂ foldered (a markdown file under <Kit>/<Class>/) | prop! required | prop* multi-valued (declared) | prop→Class! exactly one link of that class required, prop→Class+ at least one | prop→Class object link | prop:type non-string | prop{a|b} enumerated

## git-lex 0.18.1
Thing < subtexture:Thing  id!→Thing abstract createdDate:dateTime cue description fileId→File kitManaged:boolean relatedToId*→Thing substrate title updatedDate:dateTime
Note < Thing ⌂
Skill < Thing ⌂
File
LexHistoryGraph < NamedGraph
NamedGraph < sd:NamedGraph
Repo < git2:Repository  agentEmail agentName created:date genesisSha kit optionalKit version
SpoEvent  assertedIn→git2:Commit retractedIn→git2:Commit
no domain: name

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

## soul 0.13.0
Exploration < git-lex:Thing ⌂  explorationId explorationStatus{exploring|active|paused|concluded} findings hypothesis
Foundation < git-lex:Thing  foundationId! author signatory
Journal < git-lex:Thing ⌂  earthDate!:date soulDay!:integer emojimood journalId
Memory < git-lex:Thing ⌂  category{fact|preference|skill|observation|lesson|reference|decision} confidence{certain|likely|hypothesis|hunch} memoryId source
Note < git-lex:Note ⌂  noteId topic
Pursuit < git-lex:Thing ⌂  pursuitId
Skill < git-lex:Skill ⌂  skillDescription! skillId! skillAllowedTools skillArgumentHint skillInvocability{user|agent|both}
Soul < git-lex:Thing  soulId! alignment expertise role visualSignature
no domain: relatedTo
CategoryValue = {fact | preference | skill | observation | lesson | reference | decision}
ConfidenceValue = {certain | likely | hypothesis | hunch}
ExplorationStatusValue = {exploring | active | paused | concluded}
SkillInvocabilityValue = {user | agent | both}

## copia 0.36.0
Action < git-lex:Thing  shortDescription suggestsPose→Pose  = {dancing | doing-yoga | lying | posing | sitting | standing | swimming | writing}
Being < Depictable, git-lex:Thing ⌂  beingId! beingDepictedBy beingDescription beingName sceneExpression sceneGaze scenePosture
Brief < git-lex:Thing ⌂
Dream < git-lex:Thing ⌂  dreamId! fromSoulDay!:integer dreamComposedAt:dateTime dreamConsumed:boolean dreamMomentId→Moment
FamiliarLookNote < git-lex:Thing ⌂  familiarLookNoteId! lookImageId! lookMomentId!→Moment lookAnatomyReject:boolean lookBeingId→Being lookBeingMatchScore{1..5} lookDescription lookEmotiveScore{1..5} lookFeelsLikeBeing:boolean lookFilePath lookStandout:boolean lookSubstrate lookTechnicalScore{1..5} lookTechnicallySound:boolean lookTimestamp:dateTime
Group < git-lex:Thing  groupDepictedBy groupTitle
Item < Depictable, git-lex:Thing ⌂  itemId! affordance{wearable|holdable|prop} equippedByBeingId→Being inPlaceId→Place itemDepictedBy itemDescription itemName
Moment < git-lex:Thing  momentId! action→Action aestheticAppeal:decimal aestheticTechnical:decimal cameraAngle→CameraAngle cameraDistance→CameraDistance cameraFocus*→CameraFocus cameraFraming→CameraFraming cameraLens→CameraLens caption chevronString depictsId*→Depictable earthDay:date ernieImageAesScore:decimal familiar genLoras* genModel genSteps:integer gitBranch hasRegionId*→Sam3Region height:integer human inGroupId*→Group inSequenceId*→Sequence inSetId*→Set origin{conversational|conversational-private|nocturne|dream|ui-request|direct-prompt|direct-chevron|direct-raw|composed-chevron|composed-prompt|claude-code-share|import} pixelSourceMomentId→Moment pose→Pose private:boolean promptFragment promptModel qwen35vl9bCaption qwenvl8bCaption renderPrompt renderRequest renderTimestamp:dateTime sam3ExtractedAt:dateTime sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneNarrative sceneObjects* scenePosture sceneStyle seed sequence:integer sessionId sharedAt:dateTime sharedBy soulDay:integer sourceLines sourceMomentId*→Moment sourceUuids subjectView→SubjectView width:integer
Outfit < Depictable, git-lex:Thing ⌂  outfitId! includesItemId→Item outfitDepictedBy outfitDescription outfitName
Place < Depictable, git-lex:Thing ⌂  placeId! connectsToPlaceId→Place depictedBy firstVisited:date lastVisited:date placeDescription placeName sceneLighting sceneLocation sceneMood sceneObjects* sceneStyle
Pose < git-lex:Thing  shortDescription  = {arabesque | bent-over-desk | childs-pose | contrapposto | crossed-legs | diamond-legs | dive-streamline | down-dog | fetal | floating-supine | freestyle-reach | h-stance | hand-on-page | hip-pop | indian-style | leg-extension | open-body | over-the-shoulder | prone | s-curve | seated | split | spoon | straddle | supine | t-stance | treading | tree-pose | w-sit | warrior-2}
Sam3Region < git-lex:Thing  regionBbox regionDescriptor regionPolygon regionScore:decimal
Scenario < git-lex:Thing ⌂  scenarioConcept!
ScenarioTake < git-lex:Thing ⌂  relatedToId→Place! relatedToId→Scenario! relatedToId→Being+ relatedToId→Outfit+
Sequence < Group, git-lex:Thing, rdf:Seq ⌂  sequenceId!
Set < Group, git-lex:Thing, subtexture:Set ⌂  setId! setDescription
Shotlist < git-lex:Thing ⌂  relatedToId→Brief!
Texture < git-lex:Thing ⌂  dateNoticed:date spark textureId textureKind
CameraAngle  = {extreme-high-angle | extreme-low-angle | high-angle | level | low-angle}
CameraDistance  = {close-up | medium | wide}
CameraFocus  = {back | background | being | chest | ears | environment | eyes | face | feet | full-figure | group | hair | hands | hips | items | legs | lips | lower-body | neck | profile | shoulders | silhouette | thighs | torso | upper-body | waist}
CameraFraming  = {centered | rule-of-thirds | tight-crop | wide-frame}
CameraLens  = {macro-lens | normal-lens | telephoto-lens | wide-angle-lens}
Depictable  renderRule
SubjectView  = {back-quarter-view | back-view | bottom-view | front-quarter-view | front-view | side-view | top-view}
AffordanceValue = {wearable | holdable | prop}
LookScoreValue = {1..5}
OriginValue = {conversational | conversational-private | nocturne | dream | ui-request | direct-prompt | direct-chevron | direct-raw | composed-chevron | composed-prompt | claude-code-share | import}

## ravel 0.2.0
Turn < git-lex:Thing  parentTurn→Turn role text timestamp:dateTime turnId
no domain: atTurn→Turn detectionType detectorName exhibits readerName textOrigin{authored|tool_result}
TextOriginValue = {authored | tool_result}

## pan 0.4.6
Caption < Node  text!
Depth < Node  depthMapPath! depthMax!:decimal depthMin!:decimal
Embedding < Node  dim!:integer vectorPath!
Enrichment < Node  item→git-lex:Thing
Image < Media  depthData→Enrichment poseData→Enrichment regionData→RegionData sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneObjects scenePosture sceneStyle
Instance < Node  fsRoot! instanceMode! listenPort!:integer localGraph primaryGraph sourceFormat
Media < Node  mediaPath! mediaType! sourceFile! captionData→Enrichment isPicked:boolean isRejected:boolean longDescription rating{0..5} readyDate:dateTime relatedToId→git-lex:Thing shortDescription thumbnail→Thumbnail vectorData→Enrichment
Node < git-lex:Thing, subtexture:Thing  id!→git-lex:Thing createdDate:dateTime description height:integer model path precision producedDate:dateTime provider width:integer
Photoset < Node, subtexture:Set
Pose < Node  keypoints! overlayPath
Region < Node  descriptor! bbox maskPath polygon score:decimal
RegionData < Enrichment  count!:integer
Store < Node  mediaRoot!
Thumbnail < Node
RatingValue = {0..5}
