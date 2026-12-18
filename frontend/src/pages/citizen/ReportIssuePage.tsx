import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Compass, Sparkles, Wand2 } from "lucide-react";
import { Button, Card, Input, Select, Textarea } from "@/components/ui/primitives";
import { ImageUploader, VideoUploader } from "@/components/issues/MediaUploaders";
import { DuplicateWarning } from "@/components/issues/VerificationAndDuplicates";
import { IssueMap } from "@/components/maps/IssueMap";
import { api } from "@/services/api";
import type { DuplicateMatch } from "@/types";

export function ReportIssuePage() {
  const navigate = useNavigate();
  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [language, setLanguage] = useState<"en" | "hi" | "gu">("en");
  const [priority, setPriority] = useState("");
  const [affectedArea, setAffectedArea] = useState("");
  const [address, setAddress] = useState("");
  const [wardArea, setWardArea] = useState("Navrangpura");
  const [lat, setLat] = useState(23.0372);
  const [lng, setLng] = useState(72.5618);
  const [images, setImages] = useState<File[]>([]);
  const [video, setVideo] = useState<File | null>(null);

  const [aiAssist, setAiAssist] = useState<any>(null);
  const [duplicates, setDuplicates] = useState<DuplicateMatch[]>([]);
  const [checkingAI, setCheckingAI] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!categoryId && categories.length > 0) {
      setCategoryId(categories[0].id);
    }
  }, [categories, categoryId]);

  const useBrowserGPS = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(Number(pos.coords.latitude.toFixed(6)));
        setLng(Number(pos.coords.longitude.toFixed(6)));
      },
      () => setError("Browser geolocation denied or unavailable. You can click on the map to pick coordinates.")
    );
  };

  const runAIAssistantAndDuplicates = async () => {
    if (title.trim().length < 3 || description.trim().length < 5) return;
    setCheckingAI(true);
    try {
      const [assist, dupRes] = await Promise.all([
        api.reportAssist(title, description, language),
        categoryId
          ? api.checkDuplicates({
              title,
              description,
              category_id: categoryId,
              latitude: lat,
              longitude: lng,
            })
          : Promise.resolve({ matches: [] }),
      ]);
      setAiAssist(assist);
      setDuplicates(dupRes.matches || []);
      const matchedCat = categories.find(
        (c) => c.name.toLowerCase() === assist.suggested_category?.toLowerCase()
      );
      if (matchedCat) setCategoryId(matchedCat.id);
    } catch {
      // keep form usable even if assist call fails
    } finally {
      setCheckingAI(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await api.createIssue({
        title,
        description,
        category_id: categoryId,
        language,
        priority: priority || undefined,
        affected_area_info: affectedArea || undefined,
        location: {
          latitude: lat,
          longitude: lng,
          address,
          ward_area: wardArea,
          city: "Ahmedabad",
        },
      });

      for (const img of images) {
        await api.uploadMedia(created.id, img, "IMAGE", true);
      }
      if (video) {
        await api.uploadMedia(created.id, video, "VIDEO", true);
      }
      navigate(`/app/issues/${created.id}`);
    } catch (err: any) {
      setError(err.message || "Failed to submit issue");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="font-display text-2xl font-extrabold">Report a Hyperlocal Problem</h1>
        <p className="text-sm text-slate-500">
          Attach visual evidence, confirm map coordinates, and review AI suggestions before submitting.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <Card className="p-6 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold">Issue Title</label>
              <Input
                required
                minLength={5}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Large pothole near society entrance"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Language</label>
              <Select value={language} onChange={(e) => setLanguage(e.target.value as any)}>
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="gu">Gujarati (ગુજરાતી)</option>
              </Select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold">Detailed Description</label>
            <Textarea
              required
              minLength={10}
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe exact landmark, impact on commuters/residents, and severity..."
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button type="button" variant="outline" size="sm" onClick={runAIAssistantAndDuplicates} disabled={checkingAI}>
              <Wand2 className="h-4 w-4 text-[#2563EB]" />
              {checkingAI ? "Analyzing..." : "Run AI Category & Duplicate Check"}
            </Button>
          </div>

          {aiAssist && (
            <div className="rounded-xl border border-blue-200 dark:border-blue-800 bg-blue-50/50 dark:bg-blue-950/30 p-4 text-xs space-y-2">
              <div className="flex items-center gap-1.5 font-bold text-[#2563EB]">
                <Sparkles className="h-4 w-4" /> AI Suggestion Preview (Review before submitting)
              </div>
              <p>
                <strong>Category:</strong> {aiAssist.suggested_category} •{" "}
                <strong>Severity:</strong> {aiAssist.suggested_severity} •{" "}
                <strong>Department:</strong> {aiAssist.suggested_department}
              </p>
              <p><strong>Summary:</strong> {aiAssist.concise_summary}</p>
              {aiAssist.missing_details_prompts?.length > 0 && (
                <ul className="list-disc pl-4 text-slate-600 dark:text-slate-300">
                  {aiAssist.missing_details_prompts.map((tip: string, i: number) => (
                    <li key={i}>{tip}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <DuplicateWarning matches={duplicates} />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold">Category</label>
              <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Optional Severity Override</label>
              <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
                <option value="">Let AI Predict Priority</option>
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="CRITICAL">Critical</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Affected Area Info</label>
              <Input value={affectedArea} onChange={(e) => setAffectedArea(e.target.value)} placeholder="e.g., 2-lane bus corridor" />
            </div>
          </div>
        </Card>

        <Card className="p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-bold">Location & Interactive Pin</h3>
            <Button type="button" size="sm" variant="outline" onClick={useBrowserGPS}>
              <Compass className="h-4 w-4 text-[#06B6D4]" /> Use My GPS Location
            </Button>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Street Address / Landmark</label>
              <Input required value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Commerce Six Roads, Navrangpura" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Ward / Neighborhood</label>
              <Input value={wardArea} onChange={(e) => setWardArea(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Latitude</label>
              <Input type="number" step="any" value={lat} onChange={(e) => setLat(Number(e.target.value))} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Longitude</label>
              <Input type="number" step="any" value={lng} onChange={(e) => setLng(Number(e.target.value))} />
            </div>
          </div>
          <p className="text-xs text-slate-500">Click anywhere on the map to adjust the exact issue pin:</p>
          <IssueMap
            pickerMode
            center={[lat, lng]}
            zoom={13}
            height="300px"
            pickedLocation={{ lat, lng }}
            onPickLocation={(newLat, newLng) => {
              setLat(newLat);
              setLng(newLng);
            }}
            showHotspots={false}
          />
        </Card>

        <Card className="p-6 space-y-5">
          <h3 className="text-base font-bold">Photos & Video Evidence</h3>
          <ImageUploader files={images} onChange={setImages} />
          <VideoUploader file={video} onChange={setVideo} />
        </Card>

        {error && <p className="text-sm font-medium text-[#DC2626]">{error}</p>}

        <Button type="submit" size="lg" disabled={submitting} className="w-full">
          {submitting ? "Submitting Report & Running AI Analysis..." : "Submit Civic Report"}
        </Button>
      </form>
    </div>
  );
}
